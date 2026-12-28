
from django.db import models


class User(models.Model):

    ROLE_CHOICES = [
        (1, 'Admin'),
        (2, 'Client'),
        (3, 'P-Employee'),
        (4, 'C-Employee'),
    ]

    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    mobile = models.CharField(max_length=15, unique=True)
    password = models.CharField(max_length=255)

    role_id = models.PositiveSmallIntegerField(
        choices=ROLE_CHOICES
    )

    # User who created this account
    created_by = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_users'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'api_users'

    def __str__(self):
        return self.username

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False
# user_details table
class UserDetails(models.Model):

    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
        ('prefer_not_to_say', 'Prefer not to say'),
    ]

    user = models.OneToOneField( User, on_delete=models.CASCADE, related_name='details' )

    date_of_birth = models.DateField( null=True, blank=True )

    gender = models.CharField( max_length=30, choices=GENDER_CHOICES, null=True, blank=True )

    alternate_mobile = models.CharField( max_length=15, null=True, blank=True )

    address = models.TextField( null=True, blank=True )

    city = models.CharField( max_length=100, null=True, blank=True )

    state = models.CharField( max_length=100, null=True, blank=True )

    country = models.CharField( max_length=100, null=True, blank=True )

    pincode = models.CharField( max_length=10, null=True, blank=True )

    profile_photo = models.ImageField( upload_to='profile_photos/', null=True, blank=True )

    company_name = models.CharField( max_length=255, null=True, blank=True )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_details'

    def __str__(self):
        return f"Details of {self.user.username}"

class Package(models.Model):

    package_name = models.CharField(max_length=150)

    package_code = models.CharField(
        max_length=100,
        unique=True
    )

    description = models.TextField(
        null=True,
        blank=True
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    validity_days = models.PositiveIntegerField(
        default=30
    )

    status = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        db_table = 'packages'
        ordering = ['-created_at']

    def __str__(self):
        return self.package_name   

class ProductModule(models.Model):

    module_name = models.CharField(max_length=150)

    module_code = models.CharField(
        max_length=100,
        unique=True
    )

    description = models.TextField(
        null=True,
        blank=True
    )

    module_url = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )

    status = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'product_modules'
        ordering = ['-created_at']

    def __str__(self):
        return self.module_name  

class PackageModule(models.Model):

    package = models.ForeignKey(
        Package,
        on_delete=models.CASCADE,
        related_name='package_modules'
    )

    module = models.ForeignKey(
        ProductModule,
        on_delete=models.PROTECT,
        related_name='module_packages'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'package_modules'
        constraints = [
            models.UniqueConstraint(
                fields=['package', 'module'],
                name='unique_package_module'
            )
        ]

    def __str__(self):
        return f"{self.package.package_name} - {self.module.module_name}" 

class ClientSubscription(models.Model):

    STATUS_CHOICES = [
        ('approved', 'Approved'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ]

    client = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='client_subscriptions'
    )

    package = models.ForeignKey(
        Package,
        on_delete=models.PROTECT,
        related_name='client_subscriptions'
    )

    # Client details snapshot
    client_name = models.CharField(max_length=150)
    client_email = models.EmailField()
    client_mobile = models.CharField(max_length=20)

    # Package details snapshot
    package_name = models.CharField(max_length=150)
    package_code = models.CharField(max_length=100)

    purchase_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    validity_days = models.PositiveIntegerField()

    # Subscription dates
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='approved'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'client_subscriptions'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.client_name} - {self.package_name}"                          