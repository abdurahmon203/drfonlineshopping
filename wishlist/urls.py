from django.urls import path, include
from rest_framework.routers import SimpleRouter
from .views import WishlistViewSet

router = SimpleRouter()
router.register('', WishlistViewSet, basename='wishlist')

urlpatterns = [
    path('', include(router.urls)),
]
