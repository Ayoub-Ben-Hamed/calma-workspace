from django.shortcuts import render


def home(request):
    """Public landing page: the visitor is invited to search a room."""
    return render(request, "home.html")
