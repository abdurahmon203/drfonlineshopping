from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from drf_spectacular.utils import extend_schema, OpenApiResponse

from .serializers import (
    UserSerializer,
    UserRegisterSerializer,
    CustomTokenObtainPairSerializer,
    LogoutSerializer
)

class RegisterView(generics.CreateAPIView):
    """
    API view to register a new user. Available to everyone.
    """
    serializer_class = UserRegisterSerializer
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @extend_schema(
        tags=["AUTH"],
        summary="Register a new user",
        description="Creates a new user account with hashed password and default USER role.",
        responses={201: UserSerializer}
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Custom Login API view using SimpleJWT.
    Returns custom claims in payload and user details in HTTP response.
    """
    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["AUTH"],
        summary="Log in user and obtain JWT tokens",
        description="Authenticates credentials and returns JWT access token, refresh token, role, email, username, and user_id."
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

class CustomTokenRefreshView(TokenRefreshView):
    """
    Custom Refresh API view to tag it in Swagger.
    """
    @extend_schema(
        tags=["AUTH"],
        summary="Refresh JWT access token",
        description="Takes a refresh type JSON web token and returns an access type JSON web token if the refresh token is valid."
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

class LogoutView(APIView):
    """
    API view to log out a user by blacklisting their refresh token.
    Requires authentication.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["AUTH"],
        request=LogoutSerializer,
        responses={
            200: OpenApiResponse(description="Successfully logged out, token blacklisted."),
            400: OpenApiResponse(description="Invalid or expired token.")
        },
        summary="Log out user and blacklist token",
        description="Blacklists the provided refresh token so it cannot be used again to refresh access tokens."
    )
    def post(self, request):
        try:
            refresh_token = request.data.get("refresh")
            if not refresh_token:
                return Response(
                    {"detail": "Refresh token is required."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response(
                {"detail": "Successfully logged out, token blacklisted."},
                status=status.HTTP_200_OK
            )
        except TokenError as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception:
            return Response(
                {"detail": "Invalid or expired token."},
                status=status.HTTP_400_BAD_REQUEST
            )

class UserProfileView(generics.RetrieveUpdateAPIView):
    """
    API view to retrieve and update the profile of the currently authenticated user.
    """
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @extend_schema(
        tags=["AUTH"],
        summary="Get current user profile",
        description="Returns details of the currently authenticated user session."
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        tags=["AUTH"],
        summary="Update current user profile (full)",
        description="Updates all profile fields for the currently authenticated user."
    )
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)

    @extend_schema(
        tags=["AUTH"],
        summary="Update current user profile (partial)",
        description="Partially updates profile fields for the currently authenticated user."
    )
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    def get_object(self):
        return self.request.user
