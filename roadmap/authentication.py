
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.settings import api_settings
from rest_framework.exceptions import AuthenticationFailed

from .models import User


class CustomJWTAuthentication(JWTAuthentication):

    def get_user(self, validated_token):

        # Step 1: Get user ID from JWT token
        try:
            user_id = validated_token[api_settings.USER_ID_CLAIM]

        except KeyError:
            raise AuthenticationFailed(
                "Token does not contain user ID"
            )

        # Step 2: Find user in our custom table
        try:
            user = User.objects.get(
                id=user_id
            )

        except User.DoesNotExist:
            raise AuthenticationFailed(
                "User not found"
            )

        # Step 3: Return custom user
        return user
