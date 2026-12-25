import unicodedata
from functools import wraps
from pathlib import Path

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST, require_http_methods

from .forms import ProductoForm, RegistroClienteForm
from .models import Producto


class StockInsuficiente(Exception):
    pass


def obtener_carrito(request):
    carrito = request.session.get('carrito', {})
    if not isinstance(carrito, dict):
        return {}
    return {
        str(producto_id): cantidad
        for producto_id, cantidad in carrito.items()
        if isinstance(cantidad, int) and not isinstance(cantidad, bool) and cantidad > 0
    }


def quitar_acentos(texto):
    texto_normalizado = unicodedata.normalize('NFKD', texto)
    return ''.join(
        caracter for caracter in texto_normalizado
        if not unicodedata.combining(caracter)
    )


def inicio(request):

    ruta_imagen = Path(__file__).resolve().parent / 'static' / 'img' / 'Inicio.png'

    contexto = {
        'nombre_tienda': 'Herbo Natura',
        'descripcion': 'El bienestar comienza con la naturaleza',
        'inicio_image_version': ruta_imagen.stat().st_mtime_ns
    }

    return render(request, 'inicio.html', contexto)


def catalogo(request):
    productos = Producto.objects.all()

    # Obtener búsqueda del usuario
    buscar = request.GET.get('buscar', '')

    carrito = obtener_carrito(request)
    productos_filtrados = []

    # Filtrar productos
    for producto in productos:
        nombre = quitar_acentos(producto.nombre.lower())
        busqueda = quitar_acentos(buscar.lower())

        if busqueda in nombre:
            producto.stock_disponible = max(
                producto.stock - carrito.get(str(producto.pk), 0),
                0,
            )
            productos_filtrados.append(producto)

    # Contar productos disponibles
    disponibles = sum(
        producto.stock - carrito.get(str(producto.pk), 0) > 0
        for producto in productos
    )

    contexto = {
        'productos': productos_filtrados,
        'disponibles': disponibles,
        'buscar': buscar,
        'carrito_cantidad': sum(carrito.values()),
    }

    return render(request, 'catalogo.html', contexto)


@require_POST
def agregar_al_carrito(request, producto_id):
    producto = Producto.objects.filter(pk=producto_id).first()
    if producto is None:
        messages.error(request, 'No encontramos ese producto.')
        return redirect('catalogo')

    carrito = obtener_carrito(request)
    clave_producto = str(producto_id)
    cantidad_en_carrito = carrito.get(clave_producto, 0)
    if cantidad_en_carrito >= producto.stock:
        messages.error(request, f'No quedan más unidades disponibles de {producto.nombre}.')
        return redirect('catalogo')

    carrito[clave_producto] = cantidad_en_carrito + 1
    request.session['carrito'] = carrito
    messages.success(request, f'{producto.nombre} se agregó al carrito.')
    return redirect('catalogo')


@require_POST
def actualizar_carrito(request, producto_id, accion):
    if accion not in {'subir', 'bajar', 'quitar'}:
        messages.error(request, 'La acción solicitada no es válida.')
        return redirect('carrito')

    producto = Producto.objects.filter(pk=producto_id).first()
    carrito = obtener_carrito(request)
    clave_producto = str(producto_id)
    cantidad = carrito.get(clave_producto, 0)

    if accion == 'quitar' or (accion == 'bajar' and cantidad <= 1):
        carrito.pop(clave_producto, None)
    elif accion == 'bajar':
        carrito[clave_producto] = cantidad - 1
    elif producto is None:
        messages.error(request, 'No encontramos ese producto.')
        return redirect('carrito')
    elif cantidad >= producto.stock:
        messages.error(request, f'No quedan más unidades disponibles de {producto.nombre}.')
    else:
        carrito[clave_producto] = cantidad + 1

    request.session['carrito'] = carrito
    return redirect('carrito')


def carrito(request):
    carrito_sesion = obtener_carrito(request)
    productos_por_id = {
        str(producto.pk): producto
        for producto in Producto.objects.all()
    }
    lineas = []

    for producto_id, cantidad in carrito_sesion.items():
        producto = productos_por_id.get(producto_id)
        if producto is not None:
            lineas.append({
                'producto': producto,
                'cantidad': cantidad,
                'subtotal': producto.precio * cantidad,
            })

    total = sum(linea['subtotal'] for linea in lineas)
    contexto = {
        'lineas_carrito': lineas,
        'total': total,
        'carrito_cantidad': sum(carrito_sesion.values()),
    }
    return render(request, 'carrito.html', contexto)


@require_http_methods(['GET', 'POST'])
def pagar(request):
    carrito_sesion = obtener_carrito(request)
    if not carrito_sesion:
        messages.info(request, 'Agrega productos al carrito antes de continuar al pago.')
        return redirect('catalogo')

    productos = Producto.objects.all()
    productos_por_id = {str(producto.pk): producto for producto in productos}
    lineas = []
    for producto_id, cantidad in carrito_sesion.items():
        producto = productos_por_id.get(producto_id)
        if producto is None:
            messages.error(request, 'Un producto del carrito ya no está disponible.')
            return redirect('carrito')
        if cantidad > producto.stock:
            messages.error(request, f'No hay suficiente stock de {producto.nombre}.')
            return redirect('carrito')
        lineas.append({
            'producto': producto,
            'cantidad': cantidad,
            'subtotal': producto.precio * cantidad,
        })

    total = sum(linea['subtotal'] for linea in lineas)
    contexto = {
        'lineas_carrito': lineas,
        'total': total,
        'carrito_cantidad': sum(carrito_sesion.values()),
    }
    if request.method == 'GET':
        return render(request, 'pagar.html', contexto)

    metodo_pago = request.POST.get('metodo_pago')
    if metodo_pago not in {'debito', 'credito'}:
        messages.error(request, 'Selecciona pago con débito o crédito para continuar.')
        return render(request, 'pagar.html', contexto, status=400)

    try:
        with transaction.atomic():
            productos_actuales = {
                str(producto.pk): producto
                for producto in Producto.objects.select_for_update()
            }
            for producto_id, cantidad in carrito_sesion.items():
                producto = productos_actuales.get(producto_id)
                if producto is None or cantidad > producto.stock:
                    raise StockInsuficiente

            for producto_id, cantidad in carrito_sesion.items():
                actualizado = Producto.objects.filter(
                    pk=productos_actuales[producto_id].pk,
                    stock__gte=cantidad,
                ).update(stock=F('stock') - cantidad)
                if actualizado != 1:
                    raise StockInsuficiente
    except StockInsuficiente:
        messages.error(request, 'El stock cambió. Revisa las cantidades de tu carrito.')
        return redirect('carrito')

    del request.session['carrito']
    return render(request, 'pago_confirmado.html', {
        'metodo_pago': 'débito' if metodo_pago == 'debito' else 'crédito',
        'total': total,
    })


def nosotros(request):

    contexto = {
        'nombre_tienda': 'Herbo Natura',
        'mision': 'Acercar las propiedades tradicionales de las plantas naturales a las personas.',
        'vision': 'Promover el bienestar y el conocimiento de las hierbas naturales.'
    }

    return render(request, 'nosotros.html', contexto)

def contacto(request):

    contexto = {
        'nombre_tienda': 'Herbo Natura',
        'correo': 'contacto@herbonatura.cl',
        'mensaje': 'Estamos aquí para orientarte sobre nuestros productos naturales.'
    }

    return render(request, 'contacto.html', contexto)


@require_http_methods(['GET', 'POST'])
def registrar_cliente(request):
    """Registra clientes públicos sin conceder permisos de administración."""
    if request.user.is_authenticated:
        return redirect('catalogo')

    if request.method == 'POST':
        form = RegistroClienteForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    cliente = form.save()
            except IntegrityError:
                form.add_error(
                    'username',
                    'Este nombre de usuario ya está registrado. Elige otro.',
                )
            else:
                login(request, cliente)
                messages.success(request, 'Tu cuenta se creó correctamente.')
                return redirect('catalogo')
    else:
        form = RegistroClienteForm()

    return render(request, 'registro.html', {'form': form})


def personal_requerido(view_func):
    """Permite gestionar productos solo a cuentas marcadas como personal."""
    @wraps(view_func)
    def comprobar_personal(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return login_required(comprobar_personal)


# --- CRUD propio de Producto (listar, crear, editar, eliminar) ---

@personal_requerido
def lista_productos(request):
    """Lista todos los productos para su gestión en tabla."""
    productos = Producto.objects.all().order_by('id')
    return render(request, 'productos/lista.html', {'productos': productos})


@personal_requerido
def crear_producto(request):
    """Crea un producto nuevo; requiere sesión iniciada."""
    if request.method == 'POST':
        form = ProductoForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Producto creado correctamente.')
            return redirect('lista_productos')
    else:
        form = ProductoForm()

    return render(request, 'productos/formulario.html', {
        'form': form,
        'titulo': 'Nuevo producto',
        'texto_boton': 'Guardar producto',
    })


@personal_requerido
def editar_producto(request, pk):
    """Edita un producto existente identificado por su pk; requiere sesión iniciada."""
    producto = get_object_or_404(Producto, pk=pk)
    if request.method == 'POST':
        # instance=producto indica que debe actualizar este registro y no crear uno nuevo.
        form = ProductoForm(request.POST, request.FILES, instance=producto)
        if form.is_valid():
            form.save()
            messages.success(request, 'Producto actualizado correctamente.')
            return redirect('lista_productos')
    else:
        form = ProductoForm(instance=producto)

    return render(request, 'productos/formulario.html', {
        'form': form,
        'titulo': f'Editar {producto.nombre}',
        'texto_boton': 'Guardar cambios',
    })


@personal_requerido
def eliminar_producto(request, pk):
    """Pide confirmación por GET y elimina el producto al confirmar por POST."""
    producto = get_object_or_404(Producto, pk=pk)
    if request.method == 'POST':
        nombre = producto.nombre
        producto.delete()
        messages.success(request, f'Se eliminó "{nombre}" correctamente.')
        return redirect('lista_productos')

    return render(request, 'productos/confirmar_eliminar.html', {'producto': producto})


