from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from common.permissions import IsOwnerOrReadOnly
from .models import Review
from .serializers import ReviewSerializer
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, extend_schema_view

@extend_schema_view(
    list=extend_schema(tags=["REVIEWS"], summary="List Reviews", description="Retrieve a list of all product reviews."),
    retrieve=extend_schema(tags=["REVIEWS"], summary="Retrieve Review", description="Retrieve details of a specific review."),
    create=extend_schema(tags=["REVIEWS"], summary="Create Review", description="Create a new review for a product."),
    update=extend_schema(tags=["REVIEWS"], summary="Update Review", description="Fully update your own review."),
    partial_update=extend_schema(tags=["REVIEWS"], summary="Partial Update Review", description="Partially update your own review."),
    destroy=extend_schema(tags=["REVIEWS"], summary="Delete Review", description="Delete your own review.")
)
class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.all().select_related('user', 'product')
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    filter_backends = (DjangoFilterBackend,)
    filterset_fields = ('product',)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
