# Herbo Natura

Aplicación web en Django para una tienda de hierbas medicinales, aromáticas y productos naturales, conectada a **TiDB Cloud**, con panel administrador, CRUD propio protegido con inicio de sesión y manejo de carrito en sesión. Desarrollada para la asignatura **Programación Back-End (Evaluación N°2)**.

---

## 1. La aplicación

**Herbo Natura** está dirigida a personas interesadas en el bienestar natural que buscan consultar hierbas y productos naturales disponibles, armar un carrito de compras con control de stock y, para quien administra la tienda, gestionar el catálogo desde páginas propias o desde el administrador de Django.

### Tablas de la base de datos (`HerboNatura/models.py`)

La aplicación define **2 tablas propias** almacenadas en MySQL en la nube (TiDB Cloud):

1. **`Producto`** (tabla principal):
   - `nombre` (`CharField`, máx. 100 caracteres)
   - `categoria` (`CharField`, máx. 100 caracteres)
   - `precio` (`PositiveIntegerField`, precio en pesos)
   - `stock` (`PositiveIntegerField`, unidades disponibles, por defecto `0`)
   - `descripcion` (`TextField`, detalle del producto)
2. **`Categoria`**:
   - `nombre` (`CharField`, máx. 100 caracteres)
   - `descripcion` (`TextField`, opcional)

### Páginas disponibles

| Ruta | Página | Acceso | Descripción |
|---|---|---|---|
| `/` | Inicio | Pública | Presentación de la tienda y acceso al catálogo |
| `/catalogo/` | Catálogo | Pública | Listado de productos con buscador por nombre sin distinguir tildes y botón para agregar al carrito |
| `/carrito/` | Carrito | Pública | Productos agregados en sesión, botones para subir/bajar/quitar cantidad y total |
| `/pagar/` | Pago de demostración | Pública | Selección de débito o crédito; descuenta stock en la base de datos (sin cobro real) |
| `/nosotros/` | Nosotros | Pública | Misión y visión de la tienda |
| `/contacto/` | Contacto | Pública | Correo y mensaje de orientación |
| `/productos/` | Lista de productos (CRUD) | Personal (`is_staff`) | Tabla de gestión con botones para crear, editar y eliminar |
| `/productos/crear/` | Crear producto (CRUD) | Personal (`is_staff`) | Formulario `POST` para registrar un nuevo producto |
| `/productos/<pk>/editar/` | Editar producto (CRUD) | Personal (`is_staff`) | Formulario `POST` precargado para modificar un producto existente |
| `/productos/<pk>/eliminar/` | Eliminar producto (CRUD) | Personal (`is_staff`) | Página de confirmación previa antes de borrar el registro por `POST` |
| `/login/` | Iniciar sesión | Pública | Inicio de sesión usando `LoginView` y `login.html` |
| `/registro/` | Crear cuenta de cliente | Pública | Registro con correo electrónico, nombre de usuario y validación de contraseña; la cuenta no recibe permisos de personal |
| `/logout/` | Cerrar sesión | `POST` | Cierre de sesión usando `LogoutView` |
| `/admin/` | Administrador de Django | Personal autorizado | Panel nativo de Django con `Producto` y `Categoria` registrados |

---

## 2. Cómo ejecutarla

### Requisitos previos
- Python 3.11 o superior (probado con Python 3.14)
- PowerShell (Windows) y conexión a una base de datos TiDB Cloud

### Pasos de instalación y ejecución

1. **Crear y activar el entorno virtual:**
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(Si PowerShell bloquea los scripts: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`)*

2. **Instalar las dependencias desde `requirements.txt`:**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Configurar la base de datos en `mysite/settings.py`:**
   En el bloque `DATABASES`, ingresar los datos de conexión de tu clúster en TiDB Cloud (`ENGINE: 'django_tidb'`, `PORT: 4000`, `OPTIONS: {'ssl_mode': 'REQUIRED'}` y reemplazar `'PASSWORD': 'xxxx'` por tu contraseña real).

4. **Crear las tablas en TiDB Cloud y cargar los datos de ejemplo:**
   ```powershell
   py manage.py migrate
   py manage.py loaddata datos.json
   ```

5. **Crear un usuario administrador (si usas una base de datos nueva):**
   ```powershell
   py manage.py createsuperuser
   ```
   Los clientes también pueden registrarse desde `/registro/`. El registro público crea cuentas sin permisos de personal; solo una cuenta autorizada puede administrar productos.

6. **Levantar el servidor de desarrollo:**
   ```powershell
   py manage.py runserver
   ```
   Luego abrir en el navegador `http://127.0.0.1:8000/`.

---

## 3. Usuario de prueba

Credenciales de la aplicación Django para iniciar sesión en `/login/` y probar el CRUD protegido y `/admin/` *(no corresponden a TiDB Cloud)*:

- **Usuario:** `pc`
- **Contraseña:** `Herbonatura2026!`

---

## 4. Cómo funciona

### Recorrido de una página (URL → Vista → Modelo → Template)
Cuando el usuario entra a una dirección como `/productos/` (o `/catalogo/`):
1. **Dirección (`mysite/urls.py` → `HerboNatura/urls.py`):** Django recibe la petición y busca la ruta coincidente (`path('productos/', views.lista_productos, name='lista_productos')`).
2. **Vista (`HerboNatura/views.py`):** Se ejecuta la función `lista_productos(request)`, la cual consulta los registros mediante el ORM de Django.
3. **Modelo (`HerboNatura/models.py`):** El modelo `Producto` traduce la consulta `Producto.objects.all().order_by('id')` a SQL sobre la tabla `HerboNatura_producto` en TiDB Cloud y devuelve los objetos.
4. **Template (`HerboNatura/templates/productos/lista.html`):** La vista llama a `render(...)` enviando la lista de `productos`. La plantilla hereda de `base.html`, recorre los productos con `{% for producto in productos %}` y genera el HTML final con Bootstrap 5.

En las vistas de creación y edición, se usa `ProductoForm` (`HerboNatura/forms.py`) dentro de formularios con `method="post"` y `{% csrf_token %}`; al guardar o al confirmar la eliminación, la vista vuelve al listado con `redirect('lista_productos')`.

### Cuentas y permisos
Los clientes pueden crear una cuenta desde `/registro/` indicando un correo electrónico válido y un nombre de usuario. Django valida la contraseña y la guarda usando su hash; el formulario no permite asignar permisos de personal. El catálogo, carrito y pago siguen disponibles para visitantes y clientes.

El listado y las acciones del CRUD (`lista_productos`, `crear_producto`, `editar_producto` y `eliminar_producto`) requieren una sesión iniciada y `user.is_staff`. Los visitantes se redirigen a `LOGIN_URL = "login"` (`/login/`) y los clientes autenticados reciben una respuesta 403. Crea y concede el rol de personal solo desde el entorno administrativo de confianza (`createsuperuser` o `/admin/`). `base.html` muestra el enlace de gestión únicamente al personal y mantiene el cierre de sesión mediante `POST` con CSRF.

### Uso de `request.session`
La aplicación guarda el carrito de compras en `request.session['carrito']`, un diccionario donde cada clave es el `id` del producto y el valor es la cantidad seleccionada.
- Al agregar productos desde `/catalogo/` (`agregar_al_carrito`) o modificar cantidades en `/carrito/` (`actualizar_carrito`), se actualiza `request.session['carrito']`.
- El context processor `carrito_cantidad` (`HerboNatura/context_processors.py`) lee `request.session.get('carrito', {})` en cada página para mostrar el total de unidades en el menú superior de `base.html`, y las vistas `carrito` y `pagar` lo usan para calcular subtotales, total y validar el stock antes de confirmar el pago de demostración.

---

## 5. Evidencias

### TiDB Cloud (SQL Editor): tablas creadas en `herbonatura_db`
![Tablas en TiDB Cloud](capturas/%283%29.png)

### TiDB Cloud (SQL Editor): consulta `SELECT * FROM HerboNatura_producto;`
![Datos de productos en TiDB Cloud](capturas/%284%29.png)

### CRUD propio en Django: creación de producto y persistencia en TiDB Cloud
![Formulario Nuevo producto](capturas/%285%29.png)
![Nuevo registro reflejado en TiDB Cloud](capturas/%286%29.png)

---

## 6. Uso de IA

### Agentes utilizados
- **ChatGPT (GPT-4o):** apoyo inicial para el diseño front end con Bootstrap 5 y la estructura de plantillas.
- **Asistente IA (Gemini en CLI / editor):** apoyo en la implementación del CRUD propio, protección de rutas, conexión a TiDB Cloud, pruebas automatizadas y revisión según la pauta.

### Prompts principales
1. *"Necesito una navbar de Bootstrap 5 con enlaces a las páginas principales y que el enlace activo se resalte automáticamente según la página actual en Django Templates."*
2. *"Quiero mostrar los productos en tarjetas Bootstrap con nombre, categoría, descripción, precio y stock, mostrando un badge 'Producto agotado' cuando el stock sea 0."*
3. *"¿Cómo hago una búsqueda por nombre en Django que no distinga mayúsculas, minúsculas ni acentos?"*
4. *"Ayúdame a implementar el CRUD propio de Producto (listar, crear, editar, eliminar con confirmación) usando ModelForm, @login_required, method='post', csrf_token y redirect."*
5. *"¿Cómo muestro en base.html si el usuario inició sesión con {% if user.is_authenticated %} y cómo cierro sesión de forma segura en Django 6?"*
6. *"¿Cómo configuro DATABASES en settings.py para conectarme a TiDB Cloud con django-tidb, puerto 4000 y ssl_mode REQUIRED?"*
7. " ¿ Como me conecto con la base de datos de TiDB Cloud dime pasa a paso ? "

### Qué se aceptó
- La estructura base con `base.html` usando `flex-column min-vh-100` para mantener el footer abajo y tarjetas Bootstrap para el catálogo y formularios.
- El uso de `ProductoForm` (`ModelForm`) para validar y estilizar de forma uniforme los formularios de crear y editar.
- El esquema de vistas protegidas con `@login_required`, confirmación en plantilla separada antes de eliminar y redirección con `redirect('lista_productos')`.
- La configuración de `DATABASES` con `django_tidb`, puerto `4000` y `ssl_mode: REQUIRED`.

### Qué se corrigió
- **Enlace activo y diseño:** la IA sugirió pasar una variable manual desde cada vista para el menú activo; se corrigió usando `request.resolver_match.url_name` directamente en `base.html`.
- **Error tipográfico y `LOGIN_URL`:** se corrigió `LOGIN_URL = "Login"` a `"login"` (en minúsculas para coincidir con `name="login"` en `urls.py`) y se corrigió en `base.html` el texto `"Ir Al administradot"` y la clase `"bi bi -gear"` a `"bi bi-gear"`.
- **Cierre de sesión:** se implementó el botón de logout dentro de un `<form method="post">` con `{% csrf_token %}` en lugar de un enlace `<a>` simple, ya que `LogoutView` exige `POST`.
- **Base de datos en TiDB:** al recibir las credenciales con `DATABASE: sys`, se corrigió creando una base de datos propia (`herbonatura_db`) para no mezclar tablas de Django con el esquema del sistema.

### Qué se descartó
- Se descartó el uso de un carrusel en la página de inicio para mantener un diseño más limpio y directo.
- Se descartó el uso de `django-crispy-forms` porque con los `widgets` de Bootstrap en `ProductoForm` los formularios quedan bien presentados sin dependencias extra.
- Se descartó leer el catálogo desde un archivo JSON estático en cada vista (como estaba al comienzo) y se reemplazó por consultas reales a los modelos en la base de datos.
