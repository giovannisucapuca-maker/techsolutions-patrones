from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.login, name="login"),
    path("logout/", views.logout, name="logout"),
    path("yo/", views.yo, name="yo"),
    path("perfil/", views.perfil, name="perfil"),
    path("cambiar-clave/", views.cambiar_clave, name="cambiar-clave"),
]
