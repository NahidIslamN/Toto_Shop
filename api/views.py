from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import CustomUser
from .serializers import *
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.contrib.auth import authenticate
import random
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.hashers import check_password
from .tasks import sent_email_to
# importing twilio
from twilio.rest import Client

# Create your views here.

class SignupView(APIView):
    def post(self, request):
        serializers = UsermodelSignupSerializer(data = request.data)
        if serializers.is_valid():
            user = serializers.save()
            otp = str(random.randint(100000, 999999))
            subject = 'Verification'
            plain_message = f"your otp is {otp}"
            sent_email_to.delay(email= user['email'], text = plain_message, subject=subject)
            user = CustomUser.objects.get(username = serializers.data['username'])
            user.otp = otp
            user.save()
            return Response({ "success": True, "message": "user create successfully!", "data": serializers.data,"email_verify_url": f"http://127.0.0.1:8000/auth/verify/{user.username}/" }, status=status.HTTP_200_OK)

        return Response({ "success": False, "message": "user not created!", "errors": serializers.errors }, status=status.HTTP_400_BAD_REQUEST)
    

class Verify_Email_Signup(APIView):
    def post(self,request, username):
        serializers = OTPSerializer(data = request.data)
        if serializers.is_valid():
            try:
                user = CustomUser.objects.get(username = username)
                otp = user.otp
                if serializers.data['otp'] == otp:
                    user.is_email_varified = True
                    otp = str(random.randint(000000, 999999))
                    user.otp = otp
                    user.save()
            
                    return Response({ "success": True, "message": "email verification successfull!", "data": {} }, status = status.HTTP_200_OK)
                
                else:
                    return Response({ "success": False, "message": "invalid otp!", "data": None }, status=status.HTTP_400_BAD_REQUEST)

            except CustomUser.DoesNotExist:
                return Response({ "success": False, "message": "user not found!", "data":None}, status=status.HTTP_400_BAD_REQUEST)

        return Response({ "success": False, "message": "validation errors!", "errors": serializers.errors }, status=status.HTTP_400_BAD_REQUEST)



class LoginView(APIView):
    def post(self,request):
        serializer = LoginSerializers(data = request.data)
        if serializer.is_valid():
            user = authenticate(username = serializer.data['username'], password = serializer.data['password'])
            if user:
                if user.is_email_varified:
                    refresh = RefreshToken.for_user(user)
                    return Response( {
                        "success":True,
                        'refresh': str(refresh),
                        'access': str(refresh.access_token),
                    }, status=status.HTTP_200_OK)
                
                otp = str(random.randint(100000, 999999))
                subject = 'Verification'
                plain_message = f"your otp is {otp}"
                sent_email_to.delay(email= user.email, text = plain_message, subject=subject)
                user.otp = otp
                user.save()
                
                return Response(
                    {
                        "success":True,
                        "message":"we sent a otp to your email!", 
                        "url_for_verify":f"http://127.0.0.1:8000/auth/verify/{serializer.data['username']}/"
                        }
                    )
            
            return Response({ "success": False, "message": "invalid username or password!", "data": None }, status=status.HTTP_400_BAD_REQUEST)   
        return Response({ "success": False, "message": "validation errors!", "errors": serializer.errors }, status=status.HTTP_400_BAD_REQUEST)
    

class ChangePassword(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request):
        user = request.user        
        serializer =  ChangePassword_serializer(data = request.data)
        if serializer.is_valid():
            hash_password = user.password
            raw_password = serializer.data['old_password']
            if check_password(raw_password, hash_password):
                user.set_password(serializer.data['new_password'])
                user.save()
                return Response({ "success": True, "message": "password changed successfully", "data": None }, status=status.HTTP_200_OK)
            else:
                return Response({ "success": False, "message": "Wrong old password!", "data": None }, status=status.HTTP_400_BAD_REQUEST )
        return Response({ "success": False, "message": "validation error!", "errors": serializer.errors }, status=status.HTTP_400_BAD_REQUEST)
    


class FogetPasswordView(APIView):
    def post(self, request):
        serializer = ForgetPasswordSerializer(data = request.data)
        if serializer.is_valid():
            try:
                user = CustomUser.objects.get(username = serializer.data['username'])
                otp = str(random.randint(000000, 999999))
                subject = 'Verification'
                plain_message = f"your otp is {otp}"
                sent_email_to.delay(email= user.email, text = plain_message, subject=subject)
                return Response(
                    {
                    "success":True,
                    "message":"otp sent to email successfull!",
                    "varification_url": f"http://127.0.0.1:8000/auth/vefiry_for_forget/{user.username}/"
                    },
                    status=status.HTTP_200_OK
                    )
            except CustomUser.DoesNotExist:
                return Response({ "success": False, "message": "invalid ursename!", "data":None }, status=status.HTTP_400_BAD_REQUEST)
        else:
            return Response(serializer.errors, status= status.HTTP_400_BAD_REQUEST)
        

class Verify_User_ForgetPassword(APIView):
    def post(self, request, username):
        serializer = OTPSerializerandPasswword(data = request.data)
        if serializer.is_valid():
            try:
                user = CustomUser.objects.get(username = username)
                otp = user.otp
                if serializer.data['otp'] == otp:
                    user.set_password(serializer.data['password'])
                    user.save()
                    otp = str(random.randint(000000, 999999))
                    user.otp = otp
                    user.status = False
                    user.save()
                    return Response({ "success": True, "message": "password changed successfully!", "data": None }, status=status.HTTP_200_OK)
                else:
                    return Response({ "success": False, "message": "invalid data!", "data": None }, status=status.HTTP_400_BAD_REQUEST)

            except CustomUser.DoesNotExist:
                return Response({ "success": False, "message": "user data not found!", "data": None }, status=status.HTTP_400_BAD_REQUEST)
        return Response({ "success": False, "message": "validation!", "errors": serializer.errors }, status=status.HTTP_400_BAD_REQUEST)
    



class Sent_varification_code_to_phone(APIView):
    def get(self, request, username):
        try:
            user = CustomUser.objects.get(username = username)
            to_number = user.phone
            account_sid = 'ACfc6f926c00eeef8ea2a3739c89a8041c'
            auth_token = '6ea3f855166060d03858674d1027e5d4'
            otp = random.randint(111111,999999)
            client = Client(account_sid, auth_token)
            message = client.messages.create(
                              from_='MG8bae0cbceac40254c1f0124d52717fee',
                              body =f'Your totoshop varification code is : {otp}',
                              to ='+8801576500995'
                          )
            print(message)
            user.otp = otp
            user.save()

            return Response({ "success": True, "message": "Sms Sent to your Twillio phone!", "data": {
                "url":"jkfjfjfjfj"
            } }, status=status.HTTP_200_OK)
            
        except CustomUser.DoesNotExist:
            return Response({ "success": False, "message": "user data not found!", "data": None }, status=status.HTTP_400_BAD_REQUEST)
   




class Verify_User_Phonenumber(APIView):
    def post(self, request, username):
        serializer = OTPSerializer(data = request.data)
        if serializer.is_valid():
            try:
                user = CustomUser.objects.get(username = username)
                otp = user.otp
                if serializer.data['otp'] == otp:
                    user.is_phone_verified = True
                    otp = str(random.randint(000000, 999999))
                    user.otp = otp
                    user.status = False
                    user.save()
                    return Response({ "success": True, "message": "phone verified!", "data": None }, status=status.HTTP_200_OK)
                else:
                    return Response({ "success": False, "message": "invalid data!", "data": None }, status=status.HTTP_400_BAD_REQUEST)

            except CustomUser.DoesNotExist:
                return Response({ "success": False, "message": "user data not found!", "data": None }, status=status.HTTP_400_BAD_REQUEST)
        return Response({ "success": False, "message": "validation!", "errors": serializer.errors }, status=status.HTTP_400_BAD_REQUEST)