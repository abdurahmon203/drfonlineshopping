from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import AccessToken

User = get_user_model()

class AuthenticationTests(APITestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user(
            email="admin@example.com",
            username="adminuser",
            password="securepassword123",
            role="ADMIN"
        )
        self.courier_user = User.objects.create_user(
            email="courier@example.com",
            username="courieruser",
            password="securepassword123",
            role="COURIER"
        )
        self.normal_user = User.objects.create_user(
            email="user@example.com",
            username="normaluser",
            password="securepassword123",
            role="USER"
        )

    def test_registration_successful(self):
        url = reverse('register')
        data = {
            "email": "newuser@example.com",
            "username": "newuser",
            "password": "newpassword123",
            "role": "USER"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['email'], data['email'])
        self.assertEqual(response.data['username'], data['username'])
        self.assertEqual(response.data['role'], data['role'])

        # Verify password is encrypted
        new_user = User.objects.get(email=data['email'])
        self.assertTrue(new_user.check_password(data['password']))

    def test_registration_default_role(self):
        url = reverse('register')
        data = {
            "email": "norole@example.com",
            "username": "noroleuser",
            "password": "newpassword123"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['role'], 'USER')

    def test_registration_duplicate_email(self):
        url = reverse('register')
        data = {
            "email": "user@example.com",
            "username": "someotherusername",
            "password": "newpassword123"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_registration_duplicate_username(self):
        url = reverse('register')
        data = {
            "email": "someother@example.com",
            "username": "normaluser",
            "password": "newpassword123"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response.data)

    def test_login_successful(self):
        url = reverse('login')
        data = {
            "email": "user@example.com",
            "password": "securepassword123"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['role'], 'USER')
        self.assertEqual(response.data['email'], 'user@example.com')
        self.assertEqual(response.data['username'], 'normaluser')
        self.assertEqual(response.data['user_id'], self.normal_user.id)

        # Check JWT claims
        access_token = response.data['access']
        token_payload = AccessToken(access_token)
        self.assertEqual(token_payload['role'], 'USER')
        self.assertEqual(token_payload['email'], 'user@example.com')
        self.assertEqual(token_payload['username'], 'normaluser')

    def test_login_invalid_credentials(self):
        url = reverse('login')
        data = {
            "email": "user@example.com",
            "password": "wrongpassword"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_successful(self):
        login_url = reverse('login')
        login_data = {
            "email": "user@example.com",
            "password": "securepassword123"
        }
        login_response = self.client.post(login_url, login_data, format='json')
        access_token = login_response.data['access']
        refresh_token = login_response.data['refresh']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')

        logout_url = reverse('logout')
        logout_response = self.client.post(logout_url, {"refresh": refresh_token}, format='json')
        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)

        # Try to refresh token, should fail now since refresh token is blacklisted
        refresh_url = reverse('token_refresh')
        refresh_response = self.client.post(refresh_url, {"refresh": refresh_token}, format='json')
        self.assertEqual(refresh_response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_without_token(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer invalidtoken')
        logout_url = reverse('logout')
        response = self.client.post(logout_url, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_retrieval(self):
        login_url = reverse('login')
        login_response = self.client.post(login_url, {
            "email": "user@example.com",
            "password": "securepassword123"
        }, format='json')
        access_token = login_response.data['access']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        profile_url = reverse('user_profile')
        response = self.client.get(profile_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'user@example.com')
        self.assertEqual(response.data['username'], 'normaluser')
        self.assertEqual(response.data['role'], 'USER')

    def test_profile_retrieval_unauthenticated(self):
        profile_url = reverse('user_profile')
        response = self.client.get(profile_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)



