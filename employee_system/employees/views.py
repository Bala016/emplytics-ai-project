from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required

from .models import Employee, Attendance, Performance
from ml_model.attrition_model import predict_attrition

import openpyxl
from django.http import HttpResponse

from dotenv import load_dotenv
import os
from google import genai

load_dotenv()

# Gemini Client
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


# =========================
# Login (Admin + Employee)
# =========================
def login_page(request):

    error = None

    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")

        # Admin Login
        user = authenticate(request, username=username, password=password)

        if user:
            request.session.pop('employee_id', None)
            login(request, user)
            return redirect('/dashboard/')

        # Employee Login
        try:
            employee = Employee.objects.get(email=username)

            if employee.password == password:
                request.session['employee_id'] = employee.id
                return redirect('/employee-dashboard/')
            else:
                error = "Invalid Password"

        except Employee.DoesNotExist:
            error = "Employee not found"

    return render(request, "employees/login.html", {"error": error})


def logout_page(request):
    logout(request)
    return redirect("/")


# =========================
# Dashboard
# =========================
@login_required
def dashboard(request):

    total_employees = Employee.objects.count()
    total_attendance = Attendance.objects.count()
    total_reviews = Performance.objects.count()

    departments = Employee.objects.values_list('department', flat=True)

    dept_counts = {}
    for dept in departments:
        dept_counts[dept] = dept_counts.get(dept, 0) + 1

    ratings = Performance.objects.values_list('rating', flat=True)

    low = 0
    medium = 0
    high = 0

    for r in ratings:
        if r <= 3:
            low += 1
        elif r <= 7:
            medium += 1
        else:
            high += 1

    context = {
        "total_employees": total_employees,
        "total_attendance": total_attendance,
        "total_reviews": total_reviews,
        "dept_labels": list(dept_counts.keys()),
        "dept_values": list(dept_counts.values()),
        "low": low,
        "medium": medium,
        "high": high
    }

    return render(request, "employees/dashboard.html", context)


# =========================
# Employee Management
# =========================
@login_required
def employee_list(request):

    if request.session.get('employee_id') and not request.user.is_authenticated:
        return redirect('/employee-dashboard/')

    query = request.GET.get('q', '').strip()
    if query:
        employees = Employee.objects.filter(
            name__icontains=query
        ) | Employee.objects.filter(
            email__icontains=query
        ) | Employee.objects.filter(
            department__icontains=query
        ) | Employee.objects.filter(
            position__icontains=query
        )
    else:
        employees = Employee.objects.all()

    return render(request, "employees/employee_list.html", {
        "employees": employees,
        "query": query
    })


@login_required
def add_employee(request):

    if request.session.get('employee_id'):
        return redirect('/employee-dashboard/')

    if request.method == "POST":

        name = request.POST['name']
        email = request.POST['email']
        department = request.POST['department']
        position = request.POST['position']
        salary = request.POST['salary']
        date_joined = request.POST['date_joined']

        password = "emp123"

        Employee.objects.create(
            name=name,
            email=email,
            password=password,
            department=department,
            position=position,
            salary=salary,
            date_joined=date_joined
        )

        return redirect('/employees/')

    return render(request, "employees/add_employee.html")


@login_required
def edit_employee(request, id):

    employee = Employee.objects.get(id=id)

    if request.method == "POST":

        employee.name = request.POST.get("name")
        employee.email = request.POST.get("email")
        employee.department = request.POST.get("department")
        employee.position = request.POST.get("position")
        employee.salary = request.POST.get("salary")

        employee.save()

        return redirect('/employees/')

    return render(request, "employees/edit_employee.html", {"employee": employee})


@login_required
def delete_employee(request, id):

    employee = Employee.objects.get(id=id)
    employee.delete()

    return redirect('/employees/')


# =========================
# Attendance
# =========================
@login_required
def attendance_page(request):

    # Restrict employees from seeing full management if logged in as employee
    if request.session.get('employee_id') and not request.user.is_authenticated:
        return redirect('/employee-dashboard/')

    employees = Employee.objects.all()
    attendance = Attendance.objects.all().order_by('-date')

    if request.method == "POST":

        emp_id = request.POST['employee_id']
        date = request.POST['date']
        status = request.POST['status']

        employee = Employee.objects.get(id=emp_id)

        # --- Validation: attendance date must be >= joining date ---
        if date < str(employee.date_joined):
            error = f"Invalid date! Employee joined on {employee.date_joined}"
            return render(request, "employees/attendance.html", {
                "employees": employees,
                "attendance": attendance,
                "error": error
            })

        Attendance.objects.create(
            employee=employee,
            date=date,
            status=status
        )

        return redirect('/attendance/')

    return render(request, "employees/attendance.html", {
        "employees": employees,
        "attendance": attendance
    })


# =========================
# Performance
# =========================
@login_required
def performance_page(request):

    if request.session.get('employee_id') and not request.user.is_authenticated:
        return redirect('/employee-dashboard/')

    employees = Employee.objects.all()
    performance = Performance.objects.all().order_by('-review_date')

    if request.method == "POST":

        emp_id = request.POST['employee_id']
        rating = request.POST['rating']
        projects = request.POST['projects_completed']
        feedback = request.POST['manager_feedback']
        review_date = request.POST['review_date']

        employee = Employee.objects.get(id=emp_id)

        Performance.objects.create(
            employee=employee,
            rating=rating,
            projects_completed=projects,
            manager_feedback=feedback,
            review_date=review_date
        )

        return redirect('/performance/')

    return render(request, "employees/performance.html", {
        "employees": employees,
        "performance": performance
    })


# =========================
# Attrition Prediction
# =========================
@login_required
def attrition_prediction(request):

    result = None
    ai_explanation = None

    if request.method == "POST":

        rating = int(request.POST['rating'])
        projects = int(request.POST['projects'])
        salary = int(request.POST['salary'])

        result = predict_attrition(rating, projects, salary)

        try:
            prompt = f"""
Explain the employee attrition prediction.

Performance Rating: {rating}
Projects Completed: {projects}
Salary: {salary}

Prediction: {result}

Give a short HR explanation.
"""

            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt
            )

            ai_explanation = response.text

        except Exception as e:

            if result == "High Attrition Risk":
                ai_explanation = "The employee shows lower performance or limited project contribution, which may increase the probability of leaving the organization."

            else:
                ai_explanation = "The employee performance and engagement indicators suggest a lower risk of attrition."

    return render(request, "employees/prediction.html", {
        "result": result,
        "ai_explanation": ai_explanation
    })


# =========================
# Employee Profile
# =========================
@login_required
def employee_profile(request, id):

    employee = Employee.objects.get(id=id)

    attendance = Attendance.objects.filter(employee=employee)
    performance = Performance.objects.filter(employee=employee)

    return render(request, "employees/employee_profile.html", {
        "employee": employee,
        "attendance": attendance,
        "performance": performance
    })


# =========================
# Export Employees Excel
# =========================
@login_required
def export_employees_excel(request):

    response = HttpResponse(content_type='application/ms-excel')
    response['Content-Disposition'] = 'attachment; filename="employees.xlsx"'

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Employees"

    headers = ["Name", "Email", "Department", "Position", "Salary", "Date Joined"]
    sheet.append(headers)

    employees = Employee.objects.all()

    for emp in employees:
        sheet.append([
            emp.name,
            emp.email,
            emp.department,
            emp.position,
            emp.salary,
            str(emp.date_joined)
        ])

    workbook.save(response)

    return response


# =========================
# Employee Dashboard
# =========================
def employee_dashboard(request):

    employee_id = request.session.get('employee_id')

    if not employee_id:
        return redirect('/')

    employee = Employee.objects.get(id=employee_id)

    performance = Performance.objects.filter(employee=employee)
    attendance = Attendance.objects.filter(employee=employee)

    return render(request, "employees/employee_dashboard.html", {
        "employee": employee,
        "performance": performance,
        "attendance": attendance
    })