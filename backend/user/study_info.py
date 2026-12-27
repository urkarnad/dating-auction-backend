"""Faculty, major and year only make sense for students; other roles may skip them."""
from rest_framework import serializers


def validate_study_info(attrs, user, required):
    """Check the `required` fields and drop a major that has no faculty."""
    role = attrs['role'] if 'role' in attrs else getattr(user, 'role', None)

    # without a role we can't tell, so ask for the fields as for a student
    if role is None or role.needs_study_info:
        errors = {}
        for field in required:
            if field in attrs:
                missing = attrs[field] is None
            else:
                missing = 'role' in attrs and user is not None and getattr(user, field) is None
            if missing:
                errors[field] = ['Заповніть це поле.']
        if errors:
            raise serializers.ValidationError(errors)

    if 'faculty' in attrs and attrs['faculty'] is None:
        attrs['major'] = None
