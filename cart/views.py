from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiResponse

from .models import Cart, CartItem
from products.models import Product
from .serializers import CartSerializer, CartItemSerializer, CartItemCreateUpdateSerializer

class CartViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    def get_cart(self, user):
        cart, created = Cart.objects.get_or_create(user=user)
        return cart

    @extend_schema(
        tags=["CART"],
        responses={200: CartSerializer},
        summary="Retrieve current user's cart",
        description="Returns the user's cart details including items, quantities, and total price."
    )
    def list(self, request):
        cart = self.get_cart(request.user)
        serializer = CartSerializer(cart)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["CART"],
        request=CartItemCreateUpdateSerializer,
        responses={
            201: CartItemSerializer,
            400: OpenApiResponse(description="Invalid request data or stock limits exceeded.")
        },
        summary="Add product to cart",
        description="Adds a product to the authenticated user's cart, or increments quantity if it already exists."
    )
    @action(detail=False, methods=['post'], url_path='add-item')
    def add_item(self, request):
        serializer = CartItemCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        cart = self.get_cart(request.user)
        product_id = serializer.validated_data['product_id']
        quantity = serializer.validated_data['quantity']
        
        product = Product.objects.get(id=product_id)
        cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)
        
        if not created:
            new_quantity = cart_item.quantity + quantity
            if product.stock < new_quantity:
                return Response(
                    {"quantity": f"Cannot add. Only {product.stock} items left in stock, and you already have {cart_item.quantity} in your cart."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            cart_item.quantity = new_quantity
        else:
            cart_item.quantity = quantity
        
        cart_item.save()
        return Response(CartItemSerializer(cart_item).data, status=status.HTTP_201_CREATED)

    @extend_schema(
        tags=["CART"],
        responses={
            200: CartItemSerializer,
            400: OpenApiResponse(description="Invalid request or stock limits exceeded."),
            404: OpenApiResponse(description="Item not found in cart.")
        },
        summary="Update item quantity in cart",
        description="Updates the quantity of a specific item in the cart."
    )
    @action(detail=False, methods=['patch'], url_path='items/(?P<item_id>[0-9]+)')
    def update_item(self, request, item_id=None):
        try:
            cart = self.get_cart(request.user)
            cart_item = CartItem.objects.get(id=item_id, cart=cart)
        except CartItem.DoesNotExist:
            return Response({"detail": "Item not found in cart."}, status=status.HTTP_404_NOT_FOUND)

        quantity = request.data.get('quantity')
        if quantity is None:
            return Response({"quantity": "This field is required."}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            quantity = int(quantity)
            if quantity <= 0:
                raise ValueError()
        except ValueError:
            return Response({"quantity": "Quantity must be a positive integer."}, status=status.HTTP_400_BAD_REQUEST)

        if cart_item.product.stock < quantity:
            return Response(
                {"quantity": f"Only {cart_item.product.stock} items left in stock."},
                status=status.HTTP_400_BAD_REQUEST
            )

        cart_item.quantity = quantity
        cart_item.save()
        return Response(CartItemSerializer(cart_item).data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["CART"],
        responses={
            204: OpenApiResponse(description="Item successfully removed."),
            404: OpenApiResponse(description="Item not found in cart.")
        },
        summary="Remove item from cart",
        description="Removes a product completely from the user's cart."
    )
    @action(detail=False, methods=['delete'], url_path='items/(?P<item_id>[0-9]+)')
    def remove_item(self, request, item_id=None):
        try:
            cart = self.get_cart(request.user)
            cart_item = CartItem.objects.get(id=item_id, cart=cart)
        except CartItem.DoesNotExist:
            return Response({"detail": "Item not found in cart."}, status=status.HTTP_404_NOT_FOUND)

        cart_item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(
        tags=["CART"],
        responses={200: OpenApiResponse(description="Cart cleared successfully.")},
        summary="Clear all items in cart",
        description="Removes all products from the authenticated user's cart."
    )
    @action(detail=False, methods=['post'], url_path='clear')
    def clear(self, request):
        cart = self.get_cart(request.user)
        cart.items.all().delete()
        return Response({"detail": "Cart cleared successfully."}, status=status.HTTP_200_OK)
