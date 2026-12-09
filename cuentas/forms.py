from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils import timezone

from .models import Usuario


class EstiloBootstrapMixin:
    """Añade las clases de Bootstrap a todos los campos de un formulario.
    Va en un mixin para reutilizarlo en el login y en el registro sin
    repetir código."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            # Los checkbox usan una clase distinta a la de los campos de texto
            if isinstance(campo.widget, forms.CheckboxInput):
                campo.widget.attrs["class"] = "form-check-input"
            else:
                campo.widget.attrs["class"] = "form-control"


class LoginForm(EstiloBootstrapMixin, AuthenticationForm):
    """Formulario de entrada con el estilo de la web.
    El mixin va primero para que su __init__ se ejecute antes que el de Django."""

    # Sustituye los textos por defecto de Django (que tratan de usted)
    # por otros que tutean, como el resto de la web. 
    error_messages = {  # noqa: RUF012
        "invalid_login": (
            "Usuario o contraseña incorrectos. "
            "Ambos campos distinguen mayúsculas y minúsculas."
        ),
        "inactive": "Esta cuenta está desactivada.",
    }


class RegistroForm(EstiloBootstrapMixin, UserCreationForm):
    """Registro de clientes. UserCreationForm ya valida las contraseñas y las
    guarda cifradas (hash), nunca en texto plano."""

    email = forms.EmailField(required=True)

    # No es un campo del modelo: solo obliga a marcar la casilla. Lo que se
    # guarda es la fecha de aceptación (ver save).
    acepta_privacidad = forms.BooleanField(
        required=True,
        label="He leído y acepto la política de privacidad",
        error_messages={"required": "Debes aceptar la política de privacidad"},
    )

    def save(self, commit=True):
        # commit=False: se obtiene el objeto sin guardarlo para poder
        # rellenar antes la fecha de aceptación
        usuario = super().save(commit=False)
        usuario.fecha_privacidad_aceptada = timezone.now()
        if commit:
            usuario.save()
        return usuario

    class Meta:
        model = Usuario
        fields = ("username", "email")

    def clean_email(self):
        """Validación en el servidor: el correo no puede estar repetido
        (sin distinguir mayúsculas)."""
        correo = self.cleaned_data["email"]
        if Usuario.objects.filter(email__iexact=correo).exists():
            raise forms.ValidationError("Ya existe una cuenta con ese correo")
        return correo
