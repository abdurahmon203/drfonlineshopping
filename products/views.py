from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response
from django_filters import rest_framework as filters
from rest_framework.filters import SearchFilter, OrderingFilter

from common.permissions import IsAdminUserOrReadOnly
from common.pagination import StandardResultsSetPagination
from .models import Category, Product, ProductImage
from .serializers import (
    CategorySerializer,
    ProductSerializer,
    ProductDetailSerializer,
    ProductImageSerializer,
    ProductImageUploadSerializer
)

class ProductFilter(filters.FilterSet):
    min_price = filters.NumberFilter(field_name="price", lookup_expr='gte')
    max_price = filters.NumberFilter(field_name="price", lookup_expr='lte')
    category_slug = filters.CharFilter(field_name="category__slug")

    class Meta:
        model = Product
        fields = ['category', 'category_slug', 'min_price', 'max_price', 'is_available']

from drf_spectacular.utils import extend_schema, extend_schema_view

@extend_schema_view(
    list=extend_schema(tags=["CATEGORIES"], summary="List Categories", description="Retrieve a list of all active categories."),
    retrieve=extend_schema(tags=["CATEGORIES"], summary="Retrieve Category", description="Retrieve details of a specific category by slug."),
    create=extend_schema(tags=["CATEGORIES"], summary="Create Category", description="Create a new category. Only accessible to Admins."),
    update=extend_schema(tags=["CATEGORIES"], summary="Update Category", description="Fully update a category. Only accessible to Admins."),
    partial_update=extend_schema(tags=["CATEGORIES"], summary="Partial Update Category", description="Partially update a category. Only accessible to Admins."),
    destroy=extend_schema(tags=["CATEGORIES"], summary="Delete Category", description="Delete a category. Only accessible to Admins.")
)
class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    permission_classes = [IsAdminUserOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    lookup_field = 'slug'

@extend_schema_view(
    list=extend_schema(tags=["PRODUCTS"], summary="List Products", description="Retrieve a list of all products with filtering, search, and pagination."),
    retrieve=extend_schema(tags=["PRODUCTS"], summary="Retrieve Product", description="Retrieve details of a specific product by slug."),
    create=extend_schema(tags=["PRODUCTS"], summary="Create Product", description="Create a new product. Only accessible to Admins."),
    update=extend_schema(tags=["PRODUCTS"], summary="Update Product", description="Fully update a product. Only accessible to Admins."),
    partial_update=extend_schema(tags=["PRODUCTS"], summary="Partial Update Product", description="Partially update a product. Only accessible to Admins."),
    destroy=extend_schema(tags=["PRODUCTS"], summary="Delete Product", description="Delete a product. Only accessible to Admins.")
)
class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all().prefetch_related('images').select_related('category')
    permission_classes = [IsAdminUserOrReadOnly]
    pagination_class = StandardResultsSetPagination
    filter_backends = (filters.DjangoFilterBackend, SearchFilter, OrderingFilter)
    filterset_class = ProductFilter
    search_fields = ('name', 'description')
    ordering_fields = ('price', 'created_at')
    ordering = ('-created_at',)
    lookup_field = 'slug'

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ProductDetailSerializer
        return ProductSerializer

    @extend_schema(
        tags=["PRODUCTS"],
        request=ProductImageUploadSerializer,
        summary="Upload Product Images",
        description="Upload multiple images for a specific product. Only accessible to Admins."
    )
    @action(detail=True, methods=['post'], parser_classes=[MultiPartParser, FormParser], url_path='upload-images')
    def upload_images(self, request, slug=None):
        """
        Custom action to upload multiple images for a product.
        Accessible only to Admins.
        """
        # Ensure only admin can upload images (extra layer of security)
        if not request.user.is_authenticated or request.user.role != 'ADMIN':
            return Response({"detail": "Only admins can upload images."}, status=status.HTTP_403_FORBIDDEN)

        product = self.get_object()
        images = request.FILES.getlist('images')
        if not images:
            return Response({"images": "No images provided in upload."}, status=status.HTTP_400_BAD_REQUEST)

        product_images = []
        for img in images:
            product_images.append(ProductImage(product=product, image=img))

        ProductImage.objects.bulk_create(product_images)
        return Response(
            {"detail": f"Successfully uploaded {len(images)} images for product {product.name}."},
            status=status.HTTP_201_CREATED
        )
