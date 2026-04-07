from django.urls import path
from . import views

urlpatterns = [

    path('', views.login_page, name='login'),
    path('logout/', views.logout_page, name='logout'),

    path('dashboard/', views.dashboard, name='dashboard'),

    path('employees/', views.employee_list, name='employees'),
    path('add_employee/', views.add_employee, name='add_employee'),
    path('employee/<int:id>/', views.employee_profile, name='employee_profile'),
    path('edit_employee/<int:id>/', views.edit_employee, name='edit_employee'),
    path('delete_employee/<int:id>/', views.delete_employee, name='delete_employee'),

    path('attendance/', views.attendance_page, name='attendance'),
    path('performance/', views.performance_page, name='performance'),

    path('prediction/', views.attrition_prediction, name='prediction'),

    path('export/employees/', views.export_employees_excel, name='export_employees'),

    path('employee-dashboard/', views.employee_dashboard, name='employee_dashboard'),

]