from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Producto


class LoginForm(AuthenticationForm):
    """Formulario de acceso con controles y textos adaptados al sitio."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-control form-control-lg',
            'placeholder': 'Ingresa tu usuario',
            'autocomplete': 'username',
            'autocapitalize': 'none',
        })
        self.fields['password'].widget.attrs.update({
            'class': 'form-control form-control-lg',
            'placeholder': 'Ingresa tu contraseña',
            'autocomplete': 'current-password',
        })


class RegistroClienteForm(UserCreationForm):
    """Registro público de clientes sin permisos administrativos."""

    email = forms.EmailField(
        label='Correo electrónico',
        max_length=254,
        widget=forms.EmailInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'tucorreo@ejemplo.com',
            'autocomplete': 'email',
        }),
    )

    class Meta(UserCreationForm.Meta):
        fields = ('username', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Nombre de usuario'
        self.fields['username'].help_text = 'Lo usarás para iniciar sesión.'
        self.fields['username'].error_messages['unique'] = (
            'Este nombre de usuario ya está registrado. Elige otro.'
        )
        self.fields['username'].widget.attrs.update({
            'class': 'form-control form-control-lg',
            'placeholder': 'Elige un nombre de usuario',
            'autocomplete': 'username',
            'autocapitalize': 'none',
        })
        self.fields['password1'].label = 'Contraseña'
        self.fields['password1'].help_text = (
            'Usa al menos 8 caracteres y evita contraseñas comunes o basadas en tu usuario.'
        )
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control form-control-lg',
            'placeholder': 'Crea una contraseña segura',
            'autocomplete': 'new-password',
        })
        self.fields['password2'].label = 'Confirmar contraseña'
        self.fields['password2'].help_text = 'Escribe nuevamente la contraseña para confirmarla.'
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control form-control-lg',
            'placeholder': 'Repite tu contraseña',
            'autocomplete': 'new-password',
        })


class ProductoForm(forms.ModelForm):
    """Formulario basado en el modelo Producto para crear y editar registros."""

    class Meta:
        model = Producto
        fields = ['nombre', 'categoria', 'precio', 'stock', 'descripcion', 'imagen']
        # Etiquetas legibles y clases Bootstrap para que cada campo se vea ordenado.
        labels = {
            'nombre': 'Nombre del producto',
            'categoria': 'Categoría',
            'precio': 'Precio ($)',
            'stock': 'Stock disponible',
            'descripcion': 'Descripción',
            'imagen': 'Imagen del producto',
        }
        help_texts = {
            'imagen': 'Selecciona una imagen desde tu dispositivo. Este campo es opcional.',
        }
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'categoria': forms.TextInput(attrs={'class': 'form-control'}),
            'precio': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'imagen': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
            }),
        }
