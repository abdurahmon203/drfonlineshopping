from rest_framework import serializers
from django.db import transaction
from django.contrib.auth import get_user_model

from .models import Order, OrderItem
from products.models import Product
from cart.models import Cart, CartItem
from accounts.serializers import UserSerializer

User = get_user_model()

class OrderItemSerializer(serializers.ModelSerializer):
    product_id = serializers.IntegerField(source='product.id', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    subtotal = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = ('id', 'product_id', 'product_name', 'quantity', 'price', 'subtotal')

    def get_subtotal(self, obj):
        return obj.price * obj.quantity

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    customer_email = serializers.EmailField(source='user.email', read_only=True)
    courier_email = serializers.EmailField(source='courier.email', read_only=True, allow_null=True)

    class Meta:
        model = Order
        fields = (
            'id', 'customer_email', 'courier', 'courier_email', 'total_price', 
            'status', 'address', 'phone_number', 'items', 'created_at'
        )
        read_only_fields = ('id', 'total_price', 'status', 'created_at', 'courier')

class OrderCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ('address', 'phone_number')

    def validate(self, attrs):
        user = self.context['request'].user
        try:
            cart = Cart.objects.get(user=user)
        except Cart.DoesNotExist:
            raise serializers.ValidationError("Your cart is empty.")

        cart_items = cart.items.all()
        if not cart_items.exists():
            raise serializers.ValidationError("Your cart is empty.")

        # Validate stock availability
        for item in cart_items:
            if item.product.stock < item.quantity:
                raise serializers.ValidationError(
                    f"Insufficient stock for {item.product.name}. Only {item.product.stock} items left, but you requested {item.quantity}."
                )
            if not item.product.is_available:
                raise serializers.ValidationError(
                    f"Product {item.product.name} is not available for purchase."
                )

        return attrs

    def create(self, validated_data):
        user = self.context['request'].user
        cart = Cart.objects.get(user=user)
        cart_items = cart.items.all()

        with transaction.atomic():
            # Calculate total price
            total_price = cart.total_price

            # Create the order
            order = Order.objects.create(
                user=user,
                total_price=total_price,
                address=validated_data['address'],
                phone_number=validated_data['phone_number'],
                status=Order.Status.PENDING
            )

            # Create order items and decrement product stock
            for item in cart_items:
                product = item.product
                price = product.discount_price if product.discount_price else product.price
                
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=item.quantity,
                    price=price
                )

                # Decrement stock
                product.stock -= item.quantity
                if product.stock == 0:
                    product.is_available = False
                product.save()

            # Clear the cart items
            cart_items.delete()

        return order

class AssignCourierSerializer(serializers.ModelSerializer):
    courier_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = Order
        fields = ('courier_id',)

    def validate_courier_id(self, value):
        try:
            courier = User.objects.get(id=value)
        except User.DoesNotExist:
            raise serializers.ValidationError("Courier user does not exist.")
        
        if courier.role != 'COURIER':
            raise serializers.ValidationError("Assigned user must be a COURIER.")
        
        return value

    def update(self, instance, validated_data):
        courier_id = validated_data['courier_id']
        courier = User.objects.get(id=courier_id)
        instance.courier = courier
        instance.status = Order.Status.CONFIRMED # auto progress status to CONFIRMED
        instance.save()
        return instance

class UpdateOrderStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ('status',)

    def validate_status(self, value):
        if value not in Order.Status.values:
            raise serializers.ValidationError("Invalid order status.")
        return value
