
from django.utils import timezone
from django.db.models import Q

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status,serializers
from django.db import transaction

from config.pagination import CustomPagination
from roadmap.models import ClientSubscription, PackageModule,User
from .models import Lead,LeadFollowUp,LeadStatusHistory
from .serializers import LeadSerializer,LeadFollowUpSerializer,LeadStatusUpdateSerializer, LeadStatusHistorySerializer



# Check user and CRM package access
def check_crm_access(user):

    # Only Client and Client Employee can access CRM
    if user.role_id == 2:
        client_id = user.id

    elif user.role_id == 4:
        client_id = user.created_by_id

        if not client_id:
            return None, "Client organization not found."

    else:
        return None, "You are not allowed to access CRM."

    # Check active approved subscription
    subscription = ClientSubscription.objects.filter(
        client_id=client_id,
        status='approved',
        end_date__gte=timezone.localdate()
    ).order_by('-end_date').first()

    if not subscription:
        return None, "You do not have an active CRM subscription."

    # Check whether CRM module is mapped to subscribed package
    crm_access = PackageModule.objects.filter(
        package_id=subscription.package_id,
        module__module_code='CRM',
        module__status=True
    ).exists()

    if not crm_access:
        return None, "CRM module is not included in your subscribed package."

    return client_id, None


# # Get leads and create lead
# @api_view(['GET', 'POST'])
# @permission_classes([IsAuthenticated])
# def manage_leads(request):

#     client_id, error = check_crm_access(request.user)

#     if error:
#         return Response({
#             'status': False,
#             'message': error
#         }, status=status.HTTP_403_FORBIDDEN)

#     # CREATE LEAD
#     if request.method == 'POST':

#         serializer = LeadSerializer(
#             data=request.data,
#             context={'request': request}
#         )

#         if serializer.is_valid():

#             # Employee-created leads are automatically assigned to that employee
#             if request.user.role_id == 4:
#                 serializer.save(
#                     client_id=client_id,
#                     created_by=request.user,
#                     assigned_to=request.user
#                 )
#             else:
#                 serializer.save(
#                     client_id=client_id,
#                     created_by=request.user
#                 )

#             return Response({
#                 'status': True,
#                 'message': 'Lead created successfully.',
#                 'data': serializer.data
#             }, status=status.HTTP_201_CREATED)

#         return Response({
#             'status': False,
#             'message': 'Validation failed.',
#             'errors': serializer.errors
#         }, status=status.HTTP_400_BAD_REQUEST)

#     # GET LEADS
#     if request.method == 'GET':

#         leads = Lead.objects.filter(client_id=client_id)

#         # Employees can see only their assigned leads
#         if request.user.role_id == 4:
#             leads = leads.filter(assigned_to=request.user)

#         # Optional filters
#         lead_status = request.query_params.get('status')
#         source = request.query_params.get('source')
#         search = request.query_params.get('search')

#         if lead_status:
#             leads = leads.filter(status=lead_status)

#         if source:
#             leads = leads.filter(source=source)

#         if search:
#             leads = leads.filter(
#                 Q(lead_name__icontains=search) |
#                 Q(email__icontains=search) |
#                 Q(mobile__icontains=search) |
#                 Q(company_name__icontains=search)
#             )

#         serializer = LeadSerializer(leads, many=True)

#         return Response({
#             'status': True,
#             'message': 'Leads fetched successfully.',
#             'count': leads.count(),
#             'data': serializer.data
#         }, status=status.HTTP_200_OK)

#added pagination to crm apis

# Get leads and create lead
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def manage_leads(request):

    client_id, error = check_crm_access(request.user)

    if error:
        return Response({
            'status': False,
            'message': error
        }, status=status.HTTP_403_FORBIDDEN)

    # CREATE LEAD
    if request.method == 'POST':

        serializer = LeadSerializer(
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():

            # Employee-created leads are automatically assigned to that employee
            if request.user.role_id == 4:
                serializer.save(
                    client_id=client_id,
                    created_by=request.user,
                    assigned_to=request.user
                )
            else:
                serializer.save(
                    client_id=client_id,
                    created_by=request.user
                )

            return Response({
                'status': True,
                'message': 'Lead created successfully.',
                'data': serializer.data
            }, status=status.HTTP_201_CREATED)

        return Response({
            'status': False,
            'message': 'Validation failed.',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    # GET LEADS
    if request.method == 'GET':

        leads = Lead.objects.filter(
            client_id=client_id
        ).order_by('-created_at')

        # Employees can see only their assigned leads
        if request.user.role_id == 4:
            leads = leads.filter(assigned_to=request.user)

        # Optional filters
        lead_status = request.query_params.get('status')
        source = request.query_params.get('source')
        search = request.query_params.get('search')

        if lead_status:
            leads = leads.filter(status=lead_status)

        if source:
            leads = leads.filter(source=source)

        if search:
            leads = leads.filter(
                Q(lead_name__icontains=search) |
                Q(email__icontains=search) |
                Q(mobile__icontains=search) |
                Q(company_name__icontains=search)
            )

        # Apply pagination
        paginator = CustomPagination()
        paginated_leads = paginator.paginate_queryset(
            leads,
            request
        )

        serializer = LeadSerializer(
            paginated_leads,
            many=True
        )

        return paginator.get_paginated_response(serializer.data)


# Get, update and delete a single lead
@api_view(['GET', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def lead_detail(request, lead_id):

    client_id, error = check_crm_access(request.user)

    if error:
        return Response({
            'status': False,
            'message': error
        }, status=status.HTTP_403_FORBIDDEN)

    leads = Lead.objects.filter(client_id=client_id)

    # Employees can access only their assigned leads
    if request.user.role_id == 4:
        leads = leads.filter(assigned_to=request.user)

    lead = leads.filter(id=lead_id).first()

    if not lead:
        return Response({
            'status': False,
            'message': 'Lead not found or you do not have access.'
        }, status=status.HTTP_404_NOT_FOUND)

    # GET LEAD DETAILS
    if request.method == 'GET':

        serializer = LeadSerializer(
            lead,
            context={'request': request}
        )

        return Response({
            'status': True,
            'message': 'Lead details fetched successfully.',
            'data': serializer.data
        }, status=status.HTTP_200_OK)

    # UPDATE LEAD
    if request.method == 'PATCH':

        serializer = LeadSerializer(
            lead,
            data=request.data,
            partial=True,
            context={'request': request}
        )

        if serializer.is_valid():

            serializer.save()

            return Response({
                'status': True,
                'message': 'Lead updated successfully.',
                'data': serializer.data
            }, status=status.HTTP_200_OK)

        return Response({
            'status': False,
            'message': 'Validation failed.',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    # DELETE LEAD
    if request.method == 'DELETE':

        lead.delete()

        return Response({
            'status': True,
            'message': 'Lead deleted successfully.'
        }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_client_employees(request):

    # Only Client can access this API
    if request.user.role_id != 2:
        return Response({
            'status': False,
            'message': 'Only Client can view their employees.'
        }, status=status.HTTP_403_FORBIDDEN)

    # Check CRM subscription access
    client_id, error = check_crm_access(request.user)

    if error:
        return Response({
            'status': False,
            'message': error
        }, status=status.HTTP_403_FORBIDDEN)

    # Get employees created by this Client
    employees = User.objects.filter(
        role_id=4,
        created_by_id=client_id
    ).order_by('username')

    employee_data = []

    for employee in employees:
        employee_data.append({
            'id': employee.id,
            'username': employee.username,
            'email': employee.email,
            'mobile': employee.mobile
        })

    return Response({
        'status': True,
        'message': 'Client employees fetched successfully.',
        'count': len(employee_data),
        'data': employee_data
    }, status=status.HTTP_200_OK)



@api_view(['POST'])
@permission_classes([IsAuthenticated])
def assign_lead(request, lead_id):

    # Only Client can assign leads
    if request.user.role_id != 2:
        return Response({
            'status': False,
            'message': 'Only Client can assign leads to employees.'
        }, status=status.HTTP_403_FORBIDDEN)

    # Check CRM subscription
    client_id, error = check_crm_access(request.user)

    if error:
        return Response({
            'status': False,
            'message': error
        }, status=status.HTTP_403_FORBIDDEN)

    # Get lead belonging to logged-in Client
    lead = Lead.objects.filter(
        id=lead_id,
        client_id=client_id
    ).first()

    if not lead:
        return Response({
            'status': False,
            'message': 'Lead not found.'
        }, status=status.HTTP_404_NOT_FOUND)

    # Prevent assigning the lead again through this first-assignment API
    if lead.assigned_to_id is not None:
        return Response({
            'status': False,
            'message': 'This lead is already assigned to an employee.'
        }, status=status.HTTP_400_BAD_REQUEST)

    # Get employee ID from request
    employee_id = request.data.get('employee_id')

    if not employee_id:
        return Response({
            'status': False,
            'message': 'Employee ID is required.'
        }, status=status.HTTP_400_BAD_REQUEST)

    # Check employee belongs to logged-in Client
    employee = User.objects.filter(
        id=employee_id,
        role_id=4,
        created_by_id=client_id
    ).first()

    if not employee:
        return Response({
            'status': False,
            'message': 'Invalid employee or employee does not belong to your organization.'
        }, status=status.HTTP_400_BAD_REQUEST)

    # Assign employee to lead
    lead.assigned_to = employee
    lead.save(update_fields=['assigned_to', 'updated_at'])

    return Response({
        'status': True,
        'message': 'Lead assigned successfully.',
        'data': {
            'lead_id': lead.id,
            'lead_name': lead.lead_name,
            'assigned_to': employee.id,
            'assigned_to_name': employee.username
        }
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def employee_assigned_leads(request):

    # Only Client Employee can access this API
    if request.user.role_id != 4:
        return Response({
            'status': False,
            'message': 'Only Client Employees can access this API.'
        }, status=status.HTTP_403_FORBIDDEN)

    # Check CRM subscription
    client_id, error = check_crm_access(request.user)

    if error:
        return Response({
            'status': False,
            'message': error
        }, status=status.HTTP_403_FORBIDDEN)

    # Get leads assigned to logged-in employee
    leads = Lead.objects.filter(
        client_id=client_id,
        assigned_to=request.user
    ).select_related(
        'client',
        'assigned_to',
        'created_by'
    ).order_by('-created_at')

    # Optional status filter
    lead_status = request.query_params.get('status')

    if lead_status:
        leads = leads.filter(status=lead_status)

    # Optional search filter
    search = request.query_params.get('search')

    if search:
        leads = leads.filter(
            Q(lead_name__icontains=search) |
            Q(email__icontains=search) |
            Q(mobile__icontains=search) |
            Q(company_name__icontains=search)
        )

    serializer = LeadSerializer(
        leads,
        many=True,
        context={'request': request}
    )

    return Response({
        'status': True,
        'message': 'Assigned leads fetched successfully.',
        'count': leads.count(),
        'data': serializer.data
    }, status=status.HTTP_200_OK)



@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_lead_followup(request, lead_id):

    # Only Client Employees can add follow-ups
    if request.user.role_id != 4:
        return Response({
            'status': False,
            'message': 'Only Client Employees can add lead follow-ups.'
        }, status=status.HTTP_403_FORBIDDEN)

    # Check CRM subscription
    client_id, error = check_crm_access(request.user)

    if error:
        return Response({
            'status': False,
            'message': error
        }, status=status.HTTP_403_FORBIDDEN)

    # Check whether lead is assigned to logged-in employee
    lead = Lead.objects.filter(
        id=lead_id,
        client_id=client_id,
        assigned_to=request.user
    ).first()

    if not lead:
        return Response({
            'status': False,
            'message': 'Lead not found or this lead is not assigned to you.'
        }, status=status.HTTP_404_NOT_FOUND)

    # Validate actual follow-up details
    serializer = LeadFollowUpSerializer(
        data=request.data,
        context={'request': request}
    )

    if not serializer.is_valid():
        return Response({
            'status': False,
            'message': 'Validation failed.',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    # Validate next follow-up date separately
    next_follow_up_date = None

    if 'next_follow_up_date' in request.data:

        try:
            next_follow_up_date = serializers.DateTimeField(
                required=False,
                allow_null=True
            ).run_validation(request.data.get('next_follow_up_date'))

        except serializers.ValidationError as e:
            return Response({
                'status': False,
                'message': 'Invalid next follow-up date.',
                'errors': e.detail
            }, status=status.HTTP_400_BAD_REQUEST)

    # Save follow-up and update lead together
    with transaction.atomic():

        followup = serializer.save(
            lead=lead,
            employee=request.user,
            created_by=request.user
        )

        # Update next follow-up date only when provided
        if 'next_follow_up_date' in request.data:

            lead.next_follow_up = next_follow_up_date

            lead.save(update_fields=[
                'next_follow_up',
                'updated_at'
            ])

    followup_data = LeadFollowUpSerializer(followup).data

    return Response({
        'status': True,
        'message': 'Lead follow-up added successfully.',
        'data': {
            'followup': followup_data,
            'next_follow_up_date': lead.next_follow_up
        }
    }, status=status.HTTP_201_CREATED)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_lead_status(request, lead_id):

    # Only Client Employee can update lead status
    if request.user.role_id != 4:
        return Response({
            'status': False,
            'message': 'Only assigned employees can update lead status.'
        }, status=status.HTTP_403_FORBIDDEN)

    # Check CRM subscription access
    client_id, error = check_crm_access(request.user)

    if error:
        return Response({
            'status': False,
            'message': error
        }, status=status.HTTP_403_FORBIDDEN)

    # Validate request data
    serializer = LeadStatusUpdateSerializer(data=request.data)

    if not serializer.is_valid():
        return Response({
            'status': False,
            'message': 'Validation failed.',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    new_status = serializer.validated_data['status']
    description = serializer.validated_data['description']

    try:
        with transaction.atomic():

            # Get only the lead assigned to the logged-in employee
            lead = Lead.objects.select_for_update().get(
                id=lead_id,
                client_id=client_id,
                assigned_to=request.user
            )

            previous_status = lead.status

            # Prevent duplicate status history
            if previous_status == new_status:
                return Response({
                    'status': False,
                    'message': 'Lead already has this status.'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Update current status in crm_leads
            lead.status = new_status
            lead.save(update_fields=['status', 'updated_at'])

            # Save status history
            history = LeadStatusHistory.objects.create(
                lead=lead,
                previous_status=previous_status,
                new_status=new_status,
                description=description,
                changed_by=request.user
            )

        return Response({
            'status': True,
            'message': 'Lead status updated successfully.',
            'data': {
                'lead_id': lead.id,
                'lead_name': lead.lead_name,
                'previous_status': previous_status,
                'new_status': new_status,
                'description': history.description,
                'changed_by': request.user.id,
                'changed_by_name': request.user.username,
                'changed_at': history.created_at
            }
        }, status=status.HTTP_200_OK)

    except Lead.DoesNotExist:
        return Response({
            'status': False,
            'message': 'Lead not found or not assigned to you.'
        }, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def lead_status_history(request, lead_id):

    # Only Client and Client Employee can view CRM status history
    if request.user.role_id not in [2, 4]:
        return Response({
            'status': False,
            'message': 'You are not allowed to access this information.'
        }, status=status.HTTP_403_FORBIDDEN)

    # Check CRM subscription access
    client_id, error = check_crm_access(request.user)

    if error:
        return Response({
            'status': False,
            'message': error
        }, status=status.HTTP_403_FORBIDDEN)

    try:
        # Client can view all organization leads.
        # Employee can view only their assigned leads.
        lead = Lead.objects.get(
            id=lead_id,
            client_id=client_id
        )

        if request.user.role_id == 4:
            if lead.assigned_to_id != request.user.id:
                return Response({
                    'status': False,
                    'message': 'You are not allowed to view this lead history.'
                }, status=status.HTTP_403_FORBIDDEN)

    except Lead.DoesNotExist:
        return Response({
            'status': False,
            'message': 'Lead not found.'
        }, status=status.HTTP_404_NOT_FOUND)

    history = LeadStatusHistory.objects.filter(
        lead=lead
    ).select_related('changed_by').order_by('-created_at')

    history_serializer = LeadStatusHistorySerializer(
        history,
        many=True
    )

    return Response({
        'status': True,
        'lead': {
            'id': lead.id,
            'lead_name': lead.lead_name,
            'current_status': lead.status,
            'current_status_display': lead.get_status_display()
        },
        'total_history': history.count(),
        'data': history_serializer.data
    }, status=status.HTTP_200_OK)        

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def lead_status_list(request):

    if request.user.role_id not in [2, 4]:
        return Response({
            'status': False,
            'message': 'You are not allowed to access CRM.'
        }, status=status.HTTP_403_FORBIDDEN)

    client_id, error = check_crm_access(request.user)

    if error:
        return Response({
            'status': False,
            'message': error
        }, status=status.HTTP_403_FORBIDDEN)

    status_list = [
        {
            'value': value,
            'label': label
        }
        for value, label in Lead.STATUS_CHOICES
    ]

    return Response({
        'status': True,
        'data': status_list
    }, status=status.HTTP_200_OK)