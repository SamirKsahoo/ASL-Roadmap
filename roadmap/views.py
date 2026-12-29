from rest_framework.decorators import api_view, permission_classes
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.hashers import check_password
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import render,get_object_or_404
from rest_framework import status
from .models import User,UserDetails,Package,ProductModule,PackageModule,ClientSubscription
from django.db import transaction
from datetime import timedelta
from django.utils import timezone
from config.email_utils import send_email
from config.pagination import CustomPagination

from .serializers import userRegistrationSerializer,UserCreateSerializer, UserListSerializer,UserDetailsSerializer,AdminUserListSerializer, AdminUserUpdateSerializer,ChangePasswordSerializer,PackageSerializer,ProductModuleSerializer,PackageModuleSerializer,ClientPackageListSerializer,ClientSubscriptionCreateSerializer, ClientSubscriptionSerializer

#Authenication process

# Create your views here.
@api_view(['POST'])
def register_user(request):

    # Step 1: Get data from React frontend
    serializer = userRegistrationSerializer(data=request.data)

    # Step 2: Validate incoming data
    if serializer.is_valid():

        # Step 3: Save user in PostgreSQL
        user = serializer.save()

        # Step 4: Prepare response
        response_data = {
            "status": True,
            "message": "User registered successfully",
            "data": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "mobile": user.mobile,
                "role_id": user.role_id,
                "role_name": user.get_role_id_display(),
                "created_at": user.created_at
            }
        }

        return Response(
            response_data,
            status=status.HTTP_201_CREATED
        )

    # Step 5: Return validation errors
    return Response(
        {
            "status": False,
            "message": "Validation failed",
            "errors": serializer.errors
        },
        status=status.HTTP_400_BAD_REQUEST
    )     
#dashboard
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard(request):

    user = request.user

    # Admin Dashboard
    if user.role_id == 1:

        total_users = User.objects.count()

        total_clients = User.objects.filter(
            role_id=2
        ).count()

        total_client_employees = User.objects.filter(
            role_id=4
        ).count()

        total_admin_employees = User.objects.filter(
            role_id=3
        ).count()

        return Response({
            "status": True,
            "role": "Admin",
            "dashboard": {
                "total_users": total_users,
                "total_clients": total_clients,
                "total_client_employees": total_client_employees,
                "total_admin_employees": total_admin_employees
            }
        }, status=status.HTTP_200_OK)


    # Client Dashboard
    elif user.role_id == 2:

        today = timezone.localdate()

        # Count active subscriptions of this client
        package_count = ClientSubscription.objects.filter(
            client_id=user.id,
            status='approved',
            end_date__gte=today
        ).count()

        # Count employees created by this client
        employee_count = User.objects.filter(
            role_id=4,
            created_by_id=user.id
        ).count()

        return Response({
            "status": True,
            "role": "Client",
            "dashboard": {
                "package_count": package_count,
                "employee_count": employee_count
            }
        }, status=status.HTTP_200_OK)


    # Admin Employee / Client Employee Dashboard
    elif user.role_id in [3, 4]:

        user_details = UserDetails.objects.filter(
            user_id=user.id
        ).first()

        details = None

        if user_details:
            details = {
                "date_of_birth": user_details.date_of_birth,
                "gender": user_details.gender,
                "alternate_mobile": user_details.alternate_mobile,
                "address": user_details.address,
                "city": user_details.city,
                "state": user_details.state,
                "country": user_details.country,
                "pincode": user_details.pincode,
                "profile_photo": (
                    request.build_absolute_uri(user_details.profile_photo.url)
                    if user_details.profile_photo else None
                ),
                "company_name": user_details.company_name
            }

        return Response({
            "status": True,
            "role": "Admin Employee" if user.role_id == 3 else "Client Employee",
            "dashboard": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "mobile": user.mobile,
                "user_details": details
            }
        }, status=status.HTTP_200_OK)


    # Invalid role
    return Response({
        "status": False,
        "message": "Invalid user role."
    }, status=status.HTTP_403_FORBIDDEN)

@api_view(['POST'])
def login_user(request):

    # Step 1: Get email and password from request
    email = request.data.get('email')
    password = request.data.get('password')

    # Step 2: Check required fields
    if not email or not password:

        return Response(
            {
                "status": False,
                "message": "Email and password are required"
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    # Step 3: Find user using email
    try:
        user = User.objects.get(email__iexact=email.strip())

    except User.DoesNotExist:

        return Response(
            {
                "status": False,
                "message": "Invalid email or password"
            },
            status=status.HTTP_401_UNAUTHORIZED
        )

    # Step 4: Check password
    if not check_password(password, user.password):

        return Response(
            {
                "status": False,
                "message": "Invalid email or password"
            },
            status=status.HTTP_401_UNAUTHORIZED
        )

    # Step 5: Generate JWT tokens
    refresh = RefreshToken.for_user(user)

    access_token = str(refresh.access_token)

    refresh_token = str(refresh)

    # Step 6: Prepare response
    response_data = {

        "status": True,

        "message": "Login successful",

        "data": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "mobile": user.mobile,
            "role_id": user.role_id,
            "role_name": user.get_role_id_display()
        },

        "tokens": {
            "refresh": refresh_token,
            "access": access_token
        }
    }

    return Response(
        response_data,
        status=status.HTTP_200_OK
    )


# @api_view(['POST', 'GET'])
# @permission_classes([IsAuthenticated])
# def manage_users(request):

#     # GET: Fetch users based on logged-in user's role
#     if request.method == 'GET':

#         logged_in_user = request.user

#         if logged_in_user.role_id == 1:

#             # Admin can see all users
#             users = User.objects.all().order_by('-id')

#         elif logged_in_user.role_id == 2:

#             # Client can see only employees created by them
#             users = User.objects.filter(
#                 created_by=logged_in_user,
#                 role_id=4
#             ).order_by('-id')

#         else:

#             # Employee can see only their own details
#             users = User.objects.filter(
#                 id=logged_in_user.id
#             )

#         serializer = UserListSerializer(
#             users,
#             many=True
#         )

#         return Response({
#             "status": True,
#             "message": "User list fetched successfully",
#             "data": serializer.data
#         }, status=status.HTTP_200_OK)

#     # POST: Create a new user
#     elif request.method == 'POST':

#         logged_in_user = request.user

#         # Only Admin and Client can create users
#         if logged_in_user.role_id not in [1, 2]:

#             return Response({
#                 "status": False,
#                 "message": "You are not authorized to create users."
#             }, status=status.HTTP_403_FORBIDDEN)

#         serializer = UserCreateSerializer(
#             data=request.data,
#             context={'request': request}
#         )

#         if serializer.is_valid():

#             user = serializer.save(
#                 created_by=logged_in_user
#             )

#             # Send welcome email
#             subject = "Welcome to ASL Roadmap"

#             message = f"""
# Hello {user.username},

# Welcome to ASL Roadmap!

# Your account has been successfully created.

# Account Details:

# Username: {user.username}
# Email: {user.email}
# Role: {user.get_role_id_display()}

# Thank you,
# ASL Roadmap Team
# """

#             email_response = send_email(
#                 to_email=user.email,
#                 subject=subject,
#                 message=message
#             )

#             return Response({
#                 "status": True,
#                 "message": "User created successfully",
#                 "email_sent": email_response["success"],
#                 "email_message": email_response["message"],
#                 "data": {
#                     "id": user.id,
#                     "username": user.username,
#                     "email": user.email,
#                     "mobile": user.mobile,
#                     "role_id": user.role_id,
#                     "role_name": user.get_role_id_display(),
#                     "created_by": user.created_by_id,
#                     "created_at": user.created_at
#                 }
#             }, status=status.HTTP_201_CREATED)

#         return Response({
#             "status": False,
#             "message": "Validation failed",
#             "errors": serializer.errors
#         }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST', 'GET'])
@permission_classes([IsAuthenticated])
def manage_users(request):

    # GET: Fetch users based on logged-in user's role
    if request.method == 'GET':

        logged_in_user = request.user

        if logged_in_user.role_id == 1:

            # Admin can see all users
            users = User.objects.all().order_by('-id')

        elif logged_in_user.role_id == 2:

            # Client can see only employees created by them
            users = User.objects.filter(
                created_by=logged_in_user,
                role_id=4
            ).order_by('-id')

        else:

            # Employee can see only their own details
            users = User.objects.filter(
                id=logged_in_user.id
            ).order_by('-id')

        # Apply pagination
        paginator = CustomPagination()
        paginated_users = paginator.paginate_queryset(users, request)

        serializer = UserListSerializer(
            paginated_users,
            many=True
        )

        return paginator.get_paginated_response(serializer.data)

    # POST: Create a new user
    elif request.method == 'POST':

        logged_in_user = request.user

        # Only Admin and Client can create users
        if logged_in_user.role_id not in [1, 2]:

            return Response({
                "status": False,
                "message": "You are not authorized to create users."
            }, status=status.HTTP_403_FORBIDDEN)

        serializer = UserCreateSerializer(
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():

            user = serializer.save(
                created_by=logged_in_user
            )

            # Send welcome email
            subject = "Welcome to ASL Roadmap"

            message = f"""
Hello {user.username},

Welcome to ASL Roadmap!

Your account has been successfully created.

Account Details:

Username: {user.username}
Email: {user.email}
Role: {user.get_role_id_display()}

Thank you,
ASL Roadmap Team
"""

            email_response = send_email(
                to_email=user.email,
                subject=subject,
                message=message
            )

            return Response({
                "status": True,
                "message": "User created successfully",
                "email_sent": email_response["success"],
                "email_message": email_response["message"],
                "data": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "mobile": user.mobile,
                    "role_id": user.role_id,
                    "role_name": user.get_role_id_display(),
                    "created_by": user.created_by_id,
                    "created_at": user.created_at
                }
            }, status=status.HTTP_201_CREATED)

        return Response({
            "status": False,
            "message": "Validation failed",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_profile(request):

    # Get the currently logged-in user from JWT token
    user = request.user

    # Prepare profile response
    response_data = {
        "status": True,
        "message": "Profile fetched successfully",
        "data": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "mobile": user.mobile,
            "role_id": user.role_id,
            "role_name": user.get_role_id_display(),
            "created_by": user.created_by_id,
            "created_at": user.created_at,
            "updated_at": user.updated_at
        }
    }

    return Response(
        response_data,
        status=status.HTTP_200_OK
    )


@api_view(['GET', 'POST', 'PATCH'])
@permission_classes([IsAuthenticated])
def user_details(request):

    # Get details of the logged-in user
    details = UserDetails.objects.filter(
        user=request.user
    ).first()

    # GET: Fetch user details
    if request.method == 'GET':

        if not details:
            return Response({
                "status": False,
                "message": "User details not found"
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = UserDetailsSerializer(
            details,
            context={'request': request}
        )

        return Response({
            "status": True,
            "message": "User details fetched successfully",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    # POST: Create user details
    elif request.method == 'POST':

        if details:
            return Response({
                "status": False,
                "message": "User details already exist. Please update them."
            }, status=status.HTTP_400_BAD_REQUEST)

        serializer = UserDetailsSerializer(
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():

            user_detail = serializer.save(
                user=request.user
            )

            return Response({
                "status": True,
                "message": "User details created successfully",
                "data": UserDetailsSerializer(
                    user_detail,
                    context={'request': request}
                ).data
            }, status=status.HTTP_201_CREATED)

        return Response({
            "status": False,
            "message": "Validation failed",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    # PATCH: Update user details
    elif request.method == 'PATCH':

        if not details:
            return Response({
                "status": False,
                "message": "User details not found. Please create them first."
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = UserDetailsSerializer(
            details,
            data=request.data,
            partial=True,
            context={'request': request}
        )

        if serializer.is_valid():

            serializer.save()

            return Response({
                "status": True,
                "message": "User details updated successfully",
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        return Response({
            "status": False,
            "message": "Validation failed",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


# Common function to check Admin access
def check_admin_access(request):

    if request.user.role_id != 1:
        return False

    return True


# # 1. Client Details API
# @api_view(['GET'])
# @permission_classes([IsAuthenticated])
# def admin_client_list(request):

#     if not check_admin_access(request):
#         return Response({
#             "status": False,
#             "message": "Only Admin can access this data."
#         }, status=status.HTTP_403_FORBIDDEN)

#     # Fetch all clients
#     users = User.objects.filter(
#         role_id=2
#     ).select_related(
#         'details',
#         'created_by'
#     ).order_by('-id')

#     serializer = AdminUserListSerializer(
#         users,
#         many=True,
#         context={'request': request}
#     )

#     return Response({
#         "status": True,
#         "message": "Client list fetched successfully",
#         "total": users.count(),
#         "data": serializer.data
#     }, status=status.HTTP_200_OK)


# # 2. Admin Employee Details API
# @api_view(['GET'])
# @permission_classes([IsAuthenticated])
# def admin_employee_list(request):

#     if not check_admin_access(request):
#         return Response({
#             "status": False,
#             "message": "Only Admin can access this data."
#         }, status=status.HTTP_403_FORBIDDEN)

#     # Fetch employees created by this Admin
#     users = User.objects.filter(
#         role_id=3,
#         created_by=request.user
#     ).select_related(
#         'details',
#         'created_by'
#     ).order_by('-id')

#     serializer = AdminUserListSerializer(
#         users,
#         many=True,
#         context={'request': request}
#     )

#     return Response({
#         "status": True,
#         "message": "Admin employee list fetched successfully",
#         "total": users.count(),
#         "data": serializer.data
#     }, status=status.HTTP_200_OK)


# # 3. Client Employee Details API
# @api_view(['GET'])
# @permission_classes([IsAuthenticated])
# def admin_client_employee_list(request):

#     if not check_admin_access(request):
#         return Response({
#             "status": False,
#             "message": "Only Admin can access this data."
#         }, status=status.HTTP_403_FORBIDDEN)

#     # Fetch employees created by Clients
#     users = User.objects.filter(
#         role_id=4,
#         created_by__role_id=2
#     ).select_related(
#         'details',
#         'created_by'
#     ).order_by('-id')

#     serializer = AdminUserListSerializer(
#         users,
#         many=True,
#         context={'request': request}
#     )

#     return Response({
#         "status": True,
#         "message": "Client employee list fetched successfully",
#         "total": users.count(),
#         "data": serializer.data
#     }, status=status.HTTP_200_OK)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_client_list(request):

    if not check_admin_access(request):
        return Response({
            "status": False,
            "message": "Only Admin can access this data."
        }, status=status.HTTP_403_FORBIDDEN)

    users = User.objects.filter(
        role_id=2
    ).select_related(
        'details',
        'created_by'
    ).order_by('-id')

    # Apply pagination
    paginator = CustomPagination()
    paginated_users = paginator.paginate_queryset(users, request)

    serializer = AdminUserListSerializer(
        paginated_users,
        many=True,
        context={'request': request}
    )

    return paginator.get_paginated_response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_employee_list(request):

    if not check_admin_access(request):
        return Response({
            "status": False,
            "message": "Only Admin can access this data."
        }, status=status.HTTP_403_FORBIDDEN)

    users = User.objects.filter(
        role_id=3,
        created_by=request.user
    ).select_related(
        'details',
        'created_by'
    ).order_by('-id')

    # Apply pagination
    paginator = CustomPagination()
    paginated_users = paginator.paginate_queryset(users, request)

    serializer = AdminUserListSerializer(
        paginated_users,
        many=True,
        context={'request': request}
    )

    return paginator.get_paginated_response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_client_employee_list(request):

    if not check_admin_access(request):
        return Response({
            "status": False,
            "message": "Only Admin can access this data."
        }, status=status.HTTP_403_FORBIDDEN)

    users = User.objects.filter(
        role_id=4,
        created_by__role_id=2
    ).select_related(
        'details',
        'created_by'
    ).order_by('-id')

    # Apply pagination
    paginator = CustomPagination()
    paginated_users = paginator.paginate_queryset(users, request)

    serializer = AdminUserListSerializer(
        paginated_users,
        many=True,
        context={'request': request}
    )

    return paginator.get_paginated_response(serializer.data)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def admin_update_user(request, user_id):

    logged_in_user = request.user

    # Admin can edit users with role 2, 3, 4
    if logged_in_user.role_id == 1:

        user = get_object_or_404(
            User,
            id=user_id,
            role_id__in=[2, 3, 4]
        )

    # Client can edit only their own employees
    elif logged_in_user.role_id == 2:

        user = get_object_or_404(
            User,
            id=user_id,
            role_id=4,
            created_by_id=logged_in_user.id
        )

    # Employees cannot edit other users
    else:
        return Response({
            "status": False,
            "message": "You do not have permission to edit this user."
        }, status=status.HTTP_403_FORBIDDEN)

    serializer = AdminUserUpdateSerializer(
        user,
        data=request.data,
        partial=True,
        context={'request': request}
    )

    if serializer.is_valid():

        with transaction.atomic():
            updated_user = serializer.save()

        updated_user = User.objects.select_related(
            'details',
            'created_by'
        ).get(id=updated_user.id)

        response_serializer = AdminUserListSerializer(
            updated_user,
            context={'request': request}
        )

        return Response({
            "status": True,
            "message": "User details updated successfully",
            "data": response_serializer.data
        }, status=status.HTTP_200_OK)

    return Response({
        "status": False,
        "message": "Validation failed",
        "errors": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)

# @api_view(['GET'])
# @permission_classes([IsAuthenticated])
# def client_own_employees(request):

#     # Only Client can access this API
#     if request.user.role_id != 2:
#         return Response({
#             "status": False,
#             "message": "Only clients can access their own employees."
#         }, status=status.HTTP_403_FORBIDDEN)

#     # Fetch employees created by logged-in client
#     employees = User.objects.filter(
#         role_id=4,
#         created_by_id=request.user.id
#     ).select_related('created_by', 'details').order_by('-created_at')

#     serializer = AdminUserListSerializer(
#         employees,
#         many=True,
#         context={'request': request}
#     )

#     return Response({
#         "status": True,
#         "message": "Own employees fetched successfully.",
#         "total_employees": employees.count(),
#         "data": serializer.data
#     }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def client_own_employees(request):

    # Only Client can access this API
    if request.user.role_id != 2:
        return Response({
            "status": False,
            "message": "Only clients can access their own employees."
        }, status=status.HTTP_403_FORBIDDEN)

    # Fetch employees created by logged-in client
    employees = User.objects.filter(
        role_id=4,
        created_by_id=request.user.id
    ).select_related(
        'created_by',
        'details'
    ).order_by('-created_at')

    # Apply pagination
    paginator = CustomPagination()
    paginated_employees = paginator.paginate_queryset(
        employees,
        request
    )

    serializer = AdminUserListSerializer(
        paginated_employees,
        many=True,
        context={'request': request}
    )

    return paginator.get_paginated_response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password(request):

    serializer = ChangePasswordSerializer(
        data=request.data,
        context={'request': request}
    )

    if serializer.is_valid():

        serializer.save()

        return Response({
            "status": True,
            "message": "Password changed successfully."
        }, status=status.HTTP_200_OK)

    return Response({
        "status": False,
        "message": "Password change failed.",
        "errors": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)

# packing API for admin ..................................
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_package(request):

    # Check Admin permission
    if request.user.role_id != 1:
        return Response({
            "status": False,
            "message": "Only Admin can create packages."
        }, status=status.HTTP_403_FORBIDDEN)

    serializer = PackageSerializer(data=request.data)

    if serializer.is_valid():

        serializer.save()

        return Response({
            "status": True,
            "message": "Package created successfully.",
            "data": serializer.data
        }, status=status.HTTP_201_CREATED)

    return Response({
        "status": False,
        "message": "Validation failed.",
        "errors": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)
    
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def package_list(request):

    if request.user.role_id != 1:
        return Response({
            "status": False,
            "message": "Only Admin can view all packages."
        }, status=status.HTTP_403_FORBIDDEN)

    packages = Package.objects.all()

    serializer = PackageSerializer(
        packages,
        many=True
    )

    return Response({
        "status": True,
        "message": "Packages fetched successfully.",
        "total": packages.count(),
        "data": serializer.data
    }, status=status.HTTP_200_OK)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def package_detail(request, package_id):

    if request.user.role_id != 1:
        return Response({
            "status": False,
            "message": "Only Admin can view package details."
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        package = Package.objects.get(id=package_id)

    except Package.DoesNotExist:
        return Response({
            "status": False,
            "message": "Package not found."
        }, status=status.HTTP_404_NOT_FOUND)

    serializer = PackageSerializer(package)

    return Response({
        "status": True,
        "message": "Package details fetched successfully.",
        "data": serializer.data
    }, status=status.HTTP_200_OK)

@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_package(request, package_id):

    if request.user.role_id != 1:
        return Response({
            "status": False,
            "message": "Only Admin can update packages."
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        package = Package.objects.get(id=package_id)

    except Package.DoesNotExist:
        return Response({
            "status": False,
            "message": "Package not found."
        }, status=status.HTTP_404_NOT_FOUND)

    serializer = PackageSerializer(
        package,
        data=request.data,
        partial=True
    )

    if serializer.is_valid():

        serializer.save()

        return Response({
            "status": True,
            "message": "Package updated successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    return Response({
        "status": False,
        "message": "Validation failed.",
        "errors": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)        

#product module...............

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_product_module(request):

    if request.user.role_id != 1:
        return Response({
            "status": False,
            "message": "Only Admin can create modules."
        }, status=status.HTTP_403_FORBIDDEN)

    serializer = ProductModuleSerializer(data=request.data)

    if serializer.is_valid():

        serializer.save()

        return Response({
            "status": True,
            "message": "Product module created successfully.",
            "data": serializer.data
        }, status=status.HTTP_201_CREATED)

    return Response({
        "status": False,
        "message": "Validation failed.",
        "errors": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def product_module_list(request):

    if request.user.role_id != 1:
        return Response({
            "status": False,
            "message": "Only Admin can view all modules."
        }, status=status.HTTP_403_FORBIDDEN)

    modules = ProductModule.objects.all()

    serializer = ProductModuleSerializer(modules, many=True)

    return Response({
        "status": True,
        "message": "Modules fetched successfully.",
        "total": modules.count(),
        "data": serializer.data
    }, status=status.HTTP_200_OK)

@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_product_module(request, module_id):

    if request.user.role_id != 1:
        return Response({
            "status": False,
            "message": "Only Admin can update modules."
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        module = ProductModule.objects.get(id=module_id)

    except ProductModule.DoesNotExist:
        return Response({
            "status": False,
            "message": "Module not found."
        }, status=status.HTTP_404_NOT_FOUND)

    serializer = ProductModuleSerializer(
        module,
        data=request.data,
        partial=True
    )

    if serializer.is_valid():

        serializer.save()

        return Response({
            "status": True,
            "message": "Module updated successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    return Response({
        "status": False,
        "message": "Validation failed.",
        "errors": serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def product_module_detail(request, module_id):

    if request.user.role_id != 1:
        return Response({
            "status": False,
            "message": "Only Admin can access this API."
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        module = ProductModule.objects.get(id=module_id)

        serializer = ProductModuleSerializer(module)

        return Response({
            "status": True,
            "message": "Product module details fetched successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    except ProductModule.DoesNotExist:
        return Response({
            "status": False,
            "message": "Product module not found."
        }, status=status.HTTP_404_NOT_FOUND)        
#package and product mapping

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def package_modules(request, package_id):

    if request.user.role_id != 1:
        return Response({
            "status": False,
            "message": "Only Admin can access this API."
        }, status=status.HTTP_403_FORBIDDEN)

    package = get_object_or_404(Package, id=package_id)

    if request.method == 'POST':

        module_id = request.data.get('module_id')

        if not module_id:
            return Response({
                "status": False,
                "message": "module_id is required."
            }, status=status.HTTP_400_BAD_REQUEST)

        module = get_object_or_404(ProductModule, id=module_id)

        if not package.status or not module.status:
            return Response({
                "status": False,
                "message": "Inactive packages or modules cannot be assigned."
            }, status=status.HTTP_400_BAD_REQUEST)

        mapping, created = PackageModule.objects.get_or_create(
            package=package,
            module=module
        )

        if not created:
            return Response({
                "status": False,
                "message": "This module is already assigned."
            }, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            "status": True,
            "message": "Module assigned successfully.",
            "data": PackageModuleSerializer(mapping).data
        }, status=status.HTTP_201_CREATED)

    mappings = PackageModule.objects.filter(
        package=package
    ).select_related('module')

    serializer = PackageModuleSerializer(mappings, many=True)

    return Response({
        "status": True,
        "message": "Package modules fetched successfully.",
        "data": serializer.data
    }, status=status.HTTP_200_OK)

@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def remove_package_module(request, package_id, module_id):

    if request.user.role_id != 1:
        return Response({
            "status": False,
            "message": "Only Admin can remove package modules."
        }, status=status.HTTP_403_FORBIDDEN)

    package = get_object_or_404(Package, id=package_id)

    mapping = get_object_or_404(
        PackageModule,
        package=package,
        module_id=module_id
    )

    mapping.delete()

    return Response({
        "status": True,
        "message": "Module removed from package successfully."
    }, status=status.HTTP_200_OK)   

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def client_package_list(request):

    # Step 1: Check Client permission
    if request.user.role_id != 2:
        return Response({
            "status": False,
            "message": "Only Clients can access available packages."
        }, status=status.HTTP_403_FORBIDDEN)

    # Step 2: Fetch active packages
    packages = Package.objects.filter(
        status=True
    ).order_by('-created_at')

    # Step 3: Serialize package details
    serializer = ClientPackageListSerializer(
        packages,
        many=True
    )

    # Step 4: Return response
    return Response({
        "status": True,
        "message": "Available packages fetched successfully.",
        "data": serializer.data
    }, status=status.HTTP_200_OK)    

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_client_subscription(request):

    # Step 1: Only Client can subscribe
    if request.user.role_id != 2:
        return Response({
            "status": False,
            "message": "Only Clients can subscribe to packages."
        }, status=status.HTTP_403_FORBIDDEN)

    # Step 2: Validate request data
    input_serializer = ClientSubscriptionCreateSerializer(
        data=request.data
    )

    if not input_serializer.is_valid():
        return Response({
            "status": False,
            "message": "Validation failed.",
            "errors": input_serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    package_id = input_serializer.validated_data['package_id']

    # Step 3: Get active package
    package = Package.objects.filter(
        id=package_id,
        status=True
    ).first()

    if not package:
        return Response({
            "status": False,
            "message": "Package not found or inactive."
        }, status=status.HTTP_404_NOT_FOUND)

    # Step 4: Check existing active subscription
    current_time = timezone.now()

    existing_subscription = ClientSubscription.objects.filter(
        client=request.user,
        package=package,
        status='approved',
        end_date__gt=current_time
    ).first()

    if existing_subscription:
        return Response({
            "status": False,
            "message": "You already have an active subscription for this package."
        }, status=status.HTTP_400_BAD_REQUEST)

    # Step 5: Calculate subscription dates
    start_date = current_time

    end_date = start_date + timedelta(
        days=package.validity_days
    )

    # Step 6: Create subscription record
    subscription = ClientSubscription.objects.create(

        client=request.user,
        package=package,

        # Client details
        client_name=request.user.username,
        client_email=request.user.email or '',
        client_mobile=request.user.mobile or '',

        # Package details
        package_name=package.package_name,
        package_code=package.package_code,
        purchase_price=package.price,
        validity_days=package.validity_days,

        # Subscription details
        start_date=start_date,
        end_date=end_date,
        status='approved'
    )

    # Step 7: Return response
    serializer = ClientSubscriptionSerializer(subscription)

    return Response({
        "status": True,
        "message": "Package subscribed successfully.",
        "data": serializer.data
    }, status=status.HTTP_201_CREATED)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def client_subscription_list(request):

    # Admin can view all subscriptions
    if request.user.role_id == 1:

        subscriptions = ClientSubscription.objects.all()

    # Client can view only their own subscriptions
    elif request.user.role_id == 2:

        subscriptions = ClientSubscription.objects.filter(
            client=request.user
        )

    else:
        return Response({
            "status": False,
            "message": "You are not authorized to view subscriptions."
        }, status=status.HTTP_403_FORBIDDEN)

    # Update expired subscriptions
    current_time = timezone.now()

    for subscription in subscriptions:
        if (
            subscription.status == 'approved'
            and subscription.end_date <= current_time
        ):
            subscription.status = 'expired'
            subscription.save(update_fields=['status', 'updated_at'])

    # Fetch subscription details
    subscriptions = subscriptions.select_related(
        'client',
        'package'
    ).order_by('-created_at')

    serializer = ClientSubscriptionSerializer(
        subscriptions,
        many=True
    )

    return Response({
        "status": True,
        "message": "Subscription details fetched successfully.",
        "total": subscriptions.count(),
        "data": serializer.data
    }, status=status.HTTP_200_OK)    
