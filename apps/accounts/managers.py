from django.contrib.auth.models import UserManager as BaseUserManager


class UserManager(BaseUserManager):
    def _validate_required_fields(self, email, student_number, password):
        if not email:
            raise ValueError("An email address is required.")
        if not student_number:
            raise ValueError("A student number is required.")
        if not password:
            raise ValueError("A password is required.")

    def create_user(
        self, username, email, student_number, password=None, **extra_fields
    ):
        self._validate_required_fields(email, student_number, password)
        return super().create_user(
            username, email, password, student_number=student_number, **extra_fields
        )

    def create_superuser(
        self, username, email, student_number, password=None, **extra_fields
    ):
        self._validate_required_fields(email, student_number, password)
        return super().create_superuser(
            username, email, password, student_number=student_number, **extra_fields
        )
