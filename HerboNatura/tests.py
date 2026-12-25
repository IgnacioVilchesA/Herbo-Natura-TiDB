from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.test import TestCase, override_settings

from .models import Producto


class CarritoTest(TestCase):
    def setUp(self):
        self.producto = Producto.objects.create(
            nombre='Melisa de prueba',
            categoria='Hierbas para infusión',
            precio=3990,
            stock=2,
            descripcion='Hojas de melisa para infusión.',
        )

    def test_catalogo_agrega_producto_actualiza_total_y_muestra_stock_restante(self):
        respuesta = self.client.get('/catalogo/')
        self.assertContains(respuesta, f'product-image-{self.producto.pk}')

        self.client.post(f'/carrito/agregar/{self.producto.pk}/')
        respuesta = self.client.get('/carrito/')

        self.assertEqual(respuesta.context['total'], 3990)
        self.assertEqual(respuesta.context['lineas_carrito'][0]['cantidad'], 1)
        self.assertContains(self.client.get('/catalogo/'), 'Disponible: 1 unidades')
        self.assertRegex(
            self.client.get('/').content.decode(),
            r'<span class="badge[^"]*">\s*1\s*</span>',
        )

        self.client.post(f'/carrito/agregar/{self.producto.pk}/')
        respuesta = self.client.get('/carrito/')
        self.assertEqual(respuesta.context['total'], 7980)
        self.assertContains(self.client.get('/catalogo/'), 'Producto agotado')

    def test_carrito_no_permite_agregar_mas_unidades_que_el_stock(self):
        url_agregar = f'/carrito/agregar/{self.producto.pk}/'
        self.client.post(url_agregar)
        self.client.post(url_agregar)
        self.client.post(url_agregar)

        self.assertEqual(self.client.session['carrito'], {str(self.producto.pk): 2})
        self.assertContains(self.client.get('/catalogo/'), 'Producto agotado')

    def test_pago_de_demostracion_descuenta_stock_y_vacia_carrito(self):
        self.client.post(f'/carrito/agregar/{self.producto.pk}/')
        respuesta = self.client.post('/pagar/', {'metodo_pago': 'debito'})

        self.assertContains(respuesta, 'No se realizó ningún cobro real.')
        self.assertContains(respuesta, 'pago con débito')
        self.assertNotIn('carrito', self.client.session)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 1)

    def test_pago_requiere_seleccionar_debito_o_credito(self):
        self.client.post(f'/carrito/agregar/{self.producto.pk}/')
        respuesta = self.client.post('/pagar/', {'metodo_pago': 'otro'})

        self.assertEqual(respuesta.status_code, 400)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 2)


class CrudProductosTest(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username='admin_prueba',
            password='ClaveSegura123!',
            is_staff=True,
        )
        self.producto = Producto.objects.create(
            nombre='Té verde',
            categoria='Hierbas para infusión',
            precio=3500,
            stock=5,
            descripcion='Hojas de té verde.',
        )

    def test_crear_editar_y_eliminar_requieren_login(self):
        for url in [
            '/productos/',
            '/productos/crear/',
            f'/productos/{self.producto.pk}/editar/',
            f'/productos/{self.producto.pk}/eliminar/',
        ]:
            respuesta = self.client.get(url)
            self.assertRedirects(respuesta, f'/login/?next={url}')

    def test_cliente_autenticado_no_puede_gestionar_productos(self):
        cliente = User.objects.create_user(
            username='cliente_prueba',
            password='ClaveSegura123!',
        )
        self.client.login(username=cliente.username, password='ClaveSegura123!')

        for url in [
            '/productos/',
            '/productos/crear/',
            f'/productos/{self.producto.pk}/editar/',
            f'/productos/{self.producto.pk}/eliminar/',
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_crud_completo_autenticado(self):
        self.client.login(username='admin_prueba', password='ClaveSegura123!')

        # Listar
        respuesta_lista = self.client.get('/productos/')
        self.assertContains(respuesta_lista, 'Té verde')
        self.assertContains(respuesta_lista, 'admin_prueba')

        # Crear
        respuesta_crear = self.client.post('/productos/crear/', {
            'nombre': 'Romero',
            'categoria': 'Hierbas aromáticas',
            'precio': 2800,
            'stock': 12,
            'descripcion': 'Romero seco seleccionado.',
        })
        self.assertRedirects(respuesta_crear, '/productos/')
        romero = Producto.objects.get(nombre='Romero')

        # Editar
        respuesta_editar = self.client.post(f'/productos/{romero.pk}/editar/', {
            'nombre': 'Romero orgánico',
            'categoria': 'Hierbas aromáticas',
            'precio': 3100,
            'stock': 10,
            'descripcion': 'Romero orgánico seleccionado.',
        })
        self.assertRedirects(respuesta_editar, '/productos/')
        romero.refresh_from_db()
        self.assertEqual(romero.nombre, 'Romero orgánico')

        # Confirmar eliminación (GET) y eliminar (POST)
        respuesta_confirm = self.client.get(f'/productos/{romero.pk}/eliminar/')
        self.assertContains(respuesta_confirm, 'Confirmar eliminación')
        respuesta_eliminar = self.client.post(f'/productos/{romero.pk}/eliminar/')
        self.assertRedirects(respuesta_eliminar, '/productos/')
        self.assertFalse(Producto.objects.filter(pk=romero.pk).exists())

    def test_crear_producto_permite_subir_imagen(self):
        self.client.login(username='admin_prueba', password='ClaveSegura123!')
        respuesta_formulario = self.client.get('/productos/crear/')
        self.assertContains(respuesta_formulario, 'Imagen del producto')
        self.assertContains(respuesta_formulario, 'multipart/form-data')

        contenido_imagen = BytesIO()
        Image.new('RGB', (1, 1), color='green').save(contenido_imagen, format='PNG')
        imagen = SimpleUploadedFile(
            'romero.png',
            contenido_imagen.getvalue(),
            content_type='image/png',
        )

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            respuesta = self.client.post('/productos/crear/', {
                'nombre': 'Romero con imagen',
                'categoria': 'Hierbas aromáticas',
                'precio': 2800,
                'stock': 12,
                'descripcion': 'Romero seco seleccionado.',
                'imagen': imagen,
            })

            self.assertRedirects(respuesta, '/productos/')
            romero = Producto.objects.get(nombre='Romero con imagen')
            self.assertTrue(romero.imagen.name.startswith('productos/'))
            self.assertTrue(romero.imagen.storage.exists(romero.imagen.name))


class LoginTest(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username='admin_login',
            password='ClaveSegura123!',
            is_staff=True,
        )

    def test_login_muestra_formulario_estilizado_y_conserva_destino(self):
        respuesta = self.client.get('/login/?next=/productos/')

        self.assertContains(respuesta, 'Acceso a tu cuenta')
        self.assertContains(respuesta, 'class="form-control form-control-lg"')
        self.assertContains(respuesta, 'name="next" value="/productos/"')
        self.assertContains(respuesta, 'href="/registro/"')

    def test_login_correcto_redirige_a_gestion_de_productos(self):
        respuesta = self.client.post('/login/?next=/productos/', {
            'username': 'admin_login',
            'password': 'ClaveSegura123!',
        })

        self.assertRedirects(respuesta, '/productos/')

    def test_cliente_al_iniciar_sesion_va_al_catalogo(self):
        User.objects.create_user(
            username='cliente_login',
            password='CompraSegura2026!',
        )
        respuesta = self.client.post('/login/', {
            'username': 'cliente_login',
            'password': 'CompraSegura2026!',
        })

        self.assertRedirects(respuesta, '/catalogo/')


class RegistroClienteTest(TestCase):
    def test_registro_crea_cliente_sin_permisos_admin_y_lo_autentica(self):
        respuesta = self.client.post('/registro/', {
            'username': 'cliente_nuevo',
            'email': 'cliente.nuevo@example.com',
            'password1': 'CompraSegura2026!',
            'password2': 'CompraSegura2026!',
            'is_staff': 'on',
            'is_superuser': 'on',
        })

        self.assertRedirects(respuesta, '/catalogo/')
        cliente = User.objects.get(username='cliente_nuevo')
        self.assertEqual(cliente.email, 'cliente.nuevo@example.com')
        self.assertTrue(cliente.check_password('CompraSegura2026!'))
        self.assertFalse(cliente.is_staff)
        self.assertFalse(cliente.is_superuser)
        self.assertEqual(
            self.client.session['_auth_user_id'],
            str(cliente.pk),
        )
        self.assertNotContains(self.client.get('/catalogo/'), 'Gestionar productos')

    def test_registro_repetido_muestra_aviso_y_no_crea_otra_cuenta(self):
        datos_registro = {
            'username': 'cliente_repetido',
            'email': 'cliente.repetido@example.com',
            'password1': 'CompraSegura2026!',
            'password2': 'CompraSegura2026!',
        }
        self.client.post('/registro/', datos_registro)
        self.client.post('/logout/')

        respuesta = self.client.post('/registro/', datos_registro)

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(
            respuesta,
            'Este nombre de usuario ya está registrado. Elige otro.',
        )
        self.assertEqual(User.objects.filter(username='cliente_repetido').count(), 1)

    def test_cliente_puede_cerrar_sesion_y_volver_a_iniciar(self):
        self.client.post('/registro/', {
            'username': 'cliente_reingreso',
            'email': 'cliente.reingreso@example.com',
            'password1': 'CompraSegura2026!',
            'password2': 'CompraSegura2026!',
        })
        self.client.post('/logout/')

        respuesta = self.client.post('/login/', {
            'username': 'cliente_reingreso',
            'password': 'CompraSegura2026!',
        })

        self.assertRedirects(respuesta, '/catalogo/')
        self.assertTrue(self.client.session.get('_auth_user_id'))

    def test_conflicto_de_usuario_muestra_error_en_vez_de_caerse(self):
        with patch(
            'HerboNatura.views.RegistroClienteForm.save',
            side_effect=IntegrityError('duplicate username'),
        ):
            respuesta = self.client.post('/registro/', {
                'username': 'cliente_con_conflicto',
                'email': 'cliente.conflicto@example.com',
                'password1': 'CompraSegura2026!',
                'password2': 'CompraSegura2026!',
            })

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(
            respuesta,
            'Este nombre de usuario ya está registrado. Elige otro.',
        )
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_registro_rechaza_contrasena_debil(self):
        respuesta = self.client.post('/registro/', {
            'username': 'cliente_debil',
            'email': 'cliente.debil@example.com',
            'password1': '12345',
            'password2': '12345',
        })

        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(User.objects.filter(username='cliente_debil').exists())
        self.assertIn('password2', respuesta.context['form'].errors)
        errores = ' '.join(respuesta.context['form'].errors['password2'])
        self.assertIn('contraseña', errores.lower())

    def test_registro_requiere_un_correo_valido(self):
        respuesta_sin_correo = self.client.post('/registro/', {
            'username': 'cliente_sin_correo',
            'password1': 'CompraSegura2026!',
            'password2': 'CompraSegura2026!',
        })
        respuesta_correo_invalido = self.client.post('/registro/', {
            'username': 'cliente_correo_invalido',
            'email': 'no-es-un-correo',
            'password1': 'CompraSegura2026!',
            'password2': 'CompraSegura2026!',
        })

        self.assertEqual(respuesta_sin_correo.status_code, 200)
        self.assertIn('email', respuesta_sin_correo.context['form'].errors)
        self.assertEqual(respuesta_correo_invalido.status_code, 200)
        self.assertIn('email', respuesta_correo_invalido.context['form'].errors)
        self.assertFalse(User.objects.filter(
            username__in=['cliente_sin_correo', 'cliente_correo_invalido'],
        ).exists())
