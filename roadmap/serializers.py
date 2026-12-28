from rest_framework import serializers
from django.contrib.auth.hashers import check_password, make_password

from .models import User, UserDetails, Package, ProductModule,PackageModule,ClientSubscription

class userRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        min_length=8
    )

    class Meta:
        model = User

        fields = [
            'id',
            'username',
            'email',
            'mobile',
            'password',
            'role_id',
            'created_at'
        ]

        read_only_fields = ['id', 'created_at']

    def validate_role_id(self, value):

        if value not in [1, 2, 3, 4]:
            raise serializers.ValidationError(
                "Invalid user role."
            )

        # Public registration must not allow Admin creation.
        if value == 1:
            raise serializers.ValidationError(
                "Admin accounts must be created by an authorized administrator."
            )

        return value

    def create(self, validated_data):

        # Convert plain password into a secure hash
        validated_data['password'] = make_password(
            validated_data['password']
        )

        # Save user in database
        user = User.objects.create(**validated_data)

        return user

class UserCreateSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        min_length=8
    )

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'mobile',
            'password',
            'role_id',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def validate_role_id(self, value):

        # Admin can create Client or P-Employee
        if self.context['request'].user.role_id == 1:
            if value not in [2, 3]:
                raise serializers.ValidationError(
                    "Admin can create only Client or P-Employee."
                )

        # Client can create only C-Employee
        elif self.context['request'].user.role_id == 2:
            if value != 4:
                raise serializers.ValidationError(
                    "Client can create only C-Employee."
                )

        return value

    def create(self, validated_data):

        validated_data['password'] = make_password(
            validated_data['password']
        )

        return User.objects.create(**validated_data)

from rest_framework import serializers
from django.contrib.auth.hashers import check_password, make_password
from .models import User


class ChangePasswordSerializer(serializers.Serializer):

    old_password = serializers.CharField(
        required=True,
        write_only=True
    )

    new_password = serializers.CharField(
        required=True,
        write_only=True,
        min_length=8
    )

    confirm_password = serializers.CharField(
        required=True,
        write_only=True
    )

    # Check whether old password is correct
    def validate_old_password(self, value):

        user = self.context['request'].user

        if not check_password(value, user.password):
            raise serializers.ValidationError(
                "Your old password is incorrect."
            )

        return value

    # Check new password and confirm password
    def validate(self, data):

        new_password = data.get('new_password')
        confirm_password = data.get('confirm_password')

        if new_password != confirm_password:
            raise serializers.ValidationError({
                "confirm_password": "New password and confirm password do not match."
            })

        if check_password(new_password, self.context['request'].user.password):
            raise serializers.ValidationError({
                "new_password": "New password must be different from your old password."
            })

        return data

    # Save the new password
    def save(self):

        user = self.context['request'].user

        new_password = self.validated_data['new_password']

        # Hash the new password before saving
        user.password = make_password(new_password)

        user.save(update_fields=['password'])

        return user



class UserListSerializer(serializers.ModelSerializer):

    role_name = serializers.CharField(
        source='get_role_id_display',
        read_only=True
    )

    created_by_name = serializers.CharField(
        source='created_by.username',
        read_only=True,
        default=None
    )

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'mobile',
            'role_id',
            'role_name',
            'created_by',
            'created_by_name',
            'created_at'
        ]        


class UserDetailsSerializer(serializers.ModelSerializer):

    class Meta:
        model = UserDetails

        fields = [
            'id',
            'user',
            'date_of_birth',
            'gender',
            'alternate_mobile',
            'address',
            'city',
            'state',
            'country',
            'pincode',
            'profile_photo',
            'company_name',
            'created_at',
            'updated_at'
        ]

        read_only_fields = [
            'id',
            'user',
            'created_at',
            'updated_at'
        ]

class AdminUserListSerializer(serializers.ModelSerializer):

    role_name = serializers.CharField(
        source='get_role_id_display',
        read_only=True
    )

    created_by_name = serializers.CharField(
        source='created_by.username',
        read_only=True,
        default=None
    )

    # Get related UserDetails table data
    details = UserDetailsSerializer(
        read_only=True
    )

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'mobile',
            'role_id',
            'role_name',
            'created_by',
            'created_by_name',
            'created_at',
            'details'
        ]


# Serializer for editing user and user details
class AdminUserUpdateSerializer(serializers.ModelSerializer):

    details = UserDetailsSerializer(
        required=False
    )

    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'mobile',
            'details'
        ]

    def update(self, instance, validated_data):

        # Separate UserDetails data
        details_data = validated_data.pop(
            'details',
            None
        )

        # Update api_users table
        for field, value in validated_data.items():
            setattr(instance, field, value)

        instance.save()

        # Update or create api_user_details record
        if details_data is not None:

            UserDetails.objects.update_or_create(
                user=instance,
                defaults=details_data
            )

        return instance

class PackageSerializer(serializers.ModelSerializer):

    class Meta:
        model = Package

        fields = [
            'id',
            'package_name',
            'package_code',
            'description',
            'price',
            'validity_days',
            'status',
            'created_at',
            'updated_at'
        ]

        read_only_fields = [
            'id',
            'created_at',
            'updated_at'
        ]



class ProductModuleSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProductModule

        fields = [
            'id',
            'module_name',
            'module_code',
            'description',
            'module_url',
            'status',
            'created_at',
            'updated_at'
        ]

        read_only_fields = [
            'id',
            'created_at',
            'updated_at'
        ]        

class PackageModuleSerializer(serializers.ModelSerializer):

    module_name = serializers.CharField(
        source='module.module_name',
        read_only=True
    )

    module_code = serializers.CharField(
        source='module.module_code',
        read_only=True
    )

    class Meta:
        model = PackageModule
        fields = [
            'id',
            'package',
            'module',
            'module_name',
            'module_code',
            'created_at'
        ]

        read_only_fields = ['id', 'created_at']

class ClientPackageListSerializer(serializers.ModelSerializer):

    modules = serializers.SerializerMethodField()

    class Meta:
        model = Package
        fields = [
            'id',
            'package_name',
            'package_code',
            'description',
            'price',
            'validity_days',
            'modules'
        ]

    def get_modules(self, obj):

        package_modules = PackageModule.objects.filter(
            package=obj,
            module__status=True
        ).select_related('module')

        modules = []

        for item in package_modules:

            modules.append({
                "id": item.module.id,
                "module_name": item.module.module_name,
                "module_code": item.module.module_code,
                "description": item.module.description,
                "module_url": item.module.module_url
            })

        return modules     

class ClientSubscriptionCreateSerializer(serializers.Serializer):

    package_id = serializers.IntegerField(required=True)

class ClientSubscriptionSerializer(serializers.ModelSerializer):

    class Meta:
        model = ClientSubscription
        fields = [
            'id',
            'client',
            'package',
            'client_name',
            'client_email',
            'client_mobile',
            'package_name',
            'package_code',
            'purchase_price',
            'validity_days',
            'start_date',
            'end_date',
            'status',
            'created_at'
        ]

        read_only_fields = fields    

class ClientSubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClientSubscription
        fields = [
            'id',
            'client',
            'package',

            # Client details
            'client_name',
            'client_email',
            'client_mobile',

            # Package details
            'package_name',
            'package_code',
            'purchase_price',
            'validity_days',

            # Subscription details
            'start_date',
            'end_date',
            'status',
            'created_at'
        ]
        read_only_fields = fields        