from django.contrib.auth.models import User
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Member
from .serializers import MemberSerializer, RegisterSerializer
from .tasks import send_registration_email
from .throttling import RegistrationRateThrottle


@extend_schema(tags=["Auth"], description="Register a new library member. Sends a welcome email asynchronously via Celery.")
class RegisterView(generics.CreateAPIView):
    
    queryset = User.objects.all()
    permission_classes = (permissions.AllowAny,)
    throttle_classes = (RegistrationRateThrottle,)
    serializer_class = RegisterSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Fire-and-forget background email task (Celery + Redis broker)
        send_registration_email.delay(user.email, user.username)

        return Response(
            {"message": "Registration successful. A welcome email has been queued."},
            status=status.HTTP_201_CREATED,
        )


@extend_schema(tags=["Auth"], description="Obtain JWT access & refresh tokens (login).")
class LoginView(TokenObtainPairView):
   

    pass


@extend_schema(tags=["Auth"], description="Blacklist the provided refresh token (logout).")
class LogoutView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({"message": "Logged out successfully."}, status=status.HTTP_205_RESET_CONTENT)
        except Exception:
            return Response({"error": "Invalid token."}, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(tags=["Auth"], description="Retrieve or update the authenticated member's profile.")
class MyProfileView(generics.RetrieveUpdateAPIView):
    

    serializer_class = MemberSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_object(self):
        return Member.objects.get(user=self.request.user)
