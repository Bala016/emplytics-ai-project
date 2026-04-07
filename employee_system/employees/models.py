from django.db import models

class Employee(models.Model):

    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=100)   # ADD THIS
    department = models.CharField(max_length=100)
    position = models.CharField(max_length=100)
    salary = models.IntegerField()
    date_joined = models.DateField()

    def __str__(self):
        return self.name


class Attendance(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    date = models.DateField()
    status = models.CharField(max_length=10)

    def __str__(self):
        return f"{self.employee.name} - {self.date}"


class Performance(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    rating = models.IntegerField()
    projects_completed = models.IntegerField()
    manager_feedback = models.TextField()
    review_date = models.DateField()

    def __str__(self):
        return f"{self.employee.name} - {self.rating}"