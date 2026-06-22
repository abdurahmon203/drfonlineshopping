from rest_framework import viewsets, mixins
from rest_framework.permissions import IsAuthenticated
from .models import Wishlist
from .serializers import WishlistSerializer
from drf_spectacular.utils import extend_schema, extend_schema_view

@extend_schema_view(
    list=extend_schema(tags=["WISHLIST"], summary="List Wishlist", description="Retrieve the authenticated user's wishlist."),
    create=extend_schema(tags=["WISHLIST"], summary="Add To Wishlist", description="Add a product to the user's wishlist."),
    destroy=extend_schema(tags=["WISHLIST"], summary="Remove From Wishlist", description="Remove a product from the user's wishlist.")
)
class WishlistViewSet(mixins.CreateModelMixin,
                      mixins.DestroyModelMixin,
                      mixins.ListModelMixin,
                      viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = WishlistSerializer

    def get_queryset(self):
        return Wishlist.objects.filter(user=self.request.user).select_related('product')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
