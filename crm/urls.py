from django.urls import path
from . import views

urlpatterns = [
      # Add lead and get all leads
    path('leads/', views.manage_leads, name='manage_leads'),

    # Get, update and delete single lead
    path('leads/<int:lead_id>/', views.lead_detail, name='lead_detail'),

    path( 'client-employees/', views.get_client_employees,name='get_client_employees' ),

    path( 'leads/<int:lead_id>/assign/', views.assign_lead, name='assign_lead' ),

    path( 'employee/assigned-leads/', views.employee_assigned_leads, name='employee_assigned_leads' ),

    path( 'leads/<int:lead_id>/followup/', views.add_lead_followup, name='add_lead_followup' ),

    path( 'leads/<int:lead_id>/status/', views.update_lead_status, name='update_lead_status' ),

    path( 'leads/<int:lead_id>/status-history/', views.lead_status_history, name='lead_status_history' ),

    path( 'status-list/', views.lead_status_list, name='lead_status_list' ),

]