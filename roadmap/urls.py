
from django.urls import path
from . import views

urlpatterns = [

    path('dashboard/', views.dashboard, name='dashboard'),

    path( 'register/', views.register_user, name='register_user' ),
    path('login/', views.login_user, name='login_user'),
    # path('profile/', views.user_profile, name='user_profile'),
    path('users/', views.manage_users, name='manage_users'),
    path('profile/', views.user_profile, name='user_profile'),
    path( 'user-details/', views.user_details, name='user_details' ),
    path( 'admin/clients/', views.admin_client_list, name='admin_client_list' ),
    path( 'admin/employees/', views.admin_employee_list, name='admin_employee_list' ),
    path( 'admin/client-employees/', views.admin_client_employee_list, name='admin_client_employee_list' ),
    path( 'admin/users/<int:user_id>/', views.admin_update_user, name='admin_update_user' ),
    path( 'client/own-employees/', views.client_own_employees, name='client_own_employees' ),
    path( 'change-password/', views.change_password, name='change_password' ),

    #packaging api..
    path('admin/packages/', views.create_package, name='create_package'),
    path('admin/packages/list/', views.package_list, name='package_list'),
    path('admin/packages/<int:package_id>/', views.package_detail, name='package_detail'),
    path('admin/packages/<int:package_id>/update/', views.update_package, name='update_package'),

    #product api......
    path('admin/modules/', views.create_product_module, name='create_product_module'),
    path('admin/modules/list/', views.product_module_list, name='product_module_list'),
    path('admin/modules/<int:module_id>/', views.product_module_detail, name='product_module_detail' ),
    path('admin/modules/<int:module_id>/update/', views.update_product_module, name='update_product_module'),

    #product and package mapping........
    path( 'admin/packages/<int:package_id>/modules/', views.package_modules, name='package_modules' ),
    path( 'admin/packages/<int:package_id>/modules/<int:module_id>/', views.remove_package_module, name='remove_package_module' ),

    #package subscription process.....
    path( 'packages/', views.client_package_list, name='client_package_list' ),
    path( 'client/subscriptions/', views.create_client_subscription, name='create_client_subscription' ),
    path( 'subscriptions/', views.client_subscription_list, name='client_subscription_list' ),


]