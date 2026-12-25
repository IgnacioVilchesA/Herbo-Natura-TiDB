from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .forms import LoginForm

urlpatterns = [
    path('', views.inicio, name='inicio'),

    path('catalogo/', views.catalogo, name='catalogo'),

    path('carrito/', views.carrito, name='carrito'),

    path('carrito/agregar/<int:producto_id>/', views.agregar_al_carrito, name='agregar_al_carrito'),

    path('carrito/<int:producto_id>/<str:accion>/', views.actualizar_carrito, name='actualizar_carrito'),

    path('pagar/', views.pagar, name='pagar'),

    path('nosotros/', views.nosotros, name='nosotros'),

    path('contacto/', views.contacto, name='contacto'),

    # Rutas del CRUD propio de Producto
    path('productos/', views.lista_productos, name='lista_productos'),
    path('productos/crear/', views.crear_producto, name='crear_producto'),
    path('productos/<int:pk>/editar/', views.editar_producto, name='editar_producto'),
    path('productos/<int:pk>/eliminar/', views.eliminar_producto, name='eliminar_producto'),

   path(
    "login/",
    auth_views.LoginView.as_view(
        template_name="login.html",
        authentication_form=LoginForm,
    ),
    name="login",
),

    path('registro/', views.registrar_cliente, name='registro_cliente'),

path(
    "logout/",
    auth_views.LogoutView.as_view(next_page="inicio"),
    name="logout",
),
]
