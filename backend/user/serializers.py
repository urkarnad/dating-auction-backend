from django.contrib.auth import authenticate
from rest_framework import serializers
from .models import Year, Gender, CustomUser
from auction.models import Role, Faculty, Major
from backend.user.social_links import validate_social_link
from backend.user.study_info import validate_study_info


class YearSerializer(serializers.ModelSerializer):
    class Meta:
        model = Year
        fields = ["id", "year"]


class GenderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Gender
        fields = ["id", "gender"]


class CustomUserSerializer(serializers.ModelSerializer):
    role = serializers.PrimaryKeyRelatedField(queryset=Role.objects.all())
    gender = serializers.PrimaryKeyRelatedField(queryset=Gender.objects.all())
    faculty = serializers.PrimaryKeyRelatedField(queryset=Faculty.objects.all(), allow_null=True)
    major = serializers.PrimaryKeyRelatedField(queryset=Major.objects.all(), allow_null=True, required=False)
    year = serializers.PrimaryKeyRelatedField(queryset=Year.objects.all(), allow_null=True, required=False)

    profile_pic = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = CustomUser
        fields = [
            "id",
            "first_name", "last_name",
            "role", "gender", "faculty", "major", "year",
            "created_at", "updated_at",
            "profile_pic",
            "facebook", "instagram", "discord_id", "soundcloud",
            "email_notifications", "is_banned", "is_staff"
        ]
        # changed only through discord.py and email_notifications.py
        read_only_fields = ["created_at", "updated_at", "discord_id", "email_notifications", "is_banned", "is_staff"]

    def get_profile_pic(self, obj):
        if obj.profile_pic:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.profile_pic.url)
            return obj.profile_pic.url
        return None

    def validate_soundcloud(self, value):
        return validate_social_link('SoundCloud', value)

    def validate_instagram(self, value):
        return validate_social_link('Instagram', value)

    def validate_facebook(self, value):
        return validate_social_link('Facebook', value)

    def validate_first_name(self, value):
        v = (value or "").strip()
        if not v:
            raise serializers.ValidationError("First name cannot be empty.")
        return v

    def validate_last_name(self, value):
        v = (value or "").strip()
        if not v:
            raise serializers.ValidationError("Last name cannot be empty.")
        return v

    def validate(self, attrs):
        validate_study_info(attrs, self.instance, required=["faculty"])

        faculty = attrs["faculty"] if "faculty" in attrs else getattr(self.instance, "faculty", None)
        # if major is explicitly present in this request, use it; else fall back to instance
        major = attrs.get("major") if "major" in attrs else getattr(self.instance, "major", None)

        if major and faculty and major.faculty_id != faculty.id:
            raise serializers.ValidationError("Selected major does not belong to the chosen faculty.")
        return attrs


class RegisterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    password = serializers.CharField(style={"input_type": "password"}, write_only=True)
    confirm_password = serializers.CharField(style={"input_type": "password"}, write_only=True)

    class Meta:
        model = CustomUser
        # never '__all__': that would let anyone register with is_superuser=true
        fields = ["email", "first_name", "last_name", "password", "confirm_password"]

    def validate_email(self, value):
        if not value.endswith("@ukma.edu.ua"):
            raise serializers.ValidationError("На жаль, реєстрація можлива лише через корпоративну пошту НаУКМА.")

        if CustomUser.objects.filter(email=value).exists():
            raise serializers.ValidationError('Користувач з цією поштою вже зареєстрований!')
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError('Паролі не збігаються!')
        return attrs

    def create(self, validated_data):
        validated_data.pop('confirm_password')
        password = validated_data.pop('password')

        user = CustomUser(**validated_data)
        user.set_password(password)
        user.save()
        return user

class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(style={"input_type": "password"}, write_only=True)

    def validate(self, attrs):
        user = authenticate(email=attrs['email'], password=attrs['password'])
        if not user:
            raise serializers.ValidationError('Дані некоректні!')
        attrs['user'] = user
        return attrs
