from django.contrib import messages
from django.shortcuts import render,redirect
from django.contrib.auth.models import User,auth

# Create your views here.
def login_view(request):
    if request.method == 'POST':
        username=request.POST.get('username')
        password=request.POST.get('password')
        user=auth.authenticate(username=username,password=password)
        if user is not None:
            auth.login(request,user)
            next_url = request.POST.get('next')

            if next_url:
                return redirect(next_url)

            return redirect('/')
        else:
            messages.info(request,"Invalid credentials")
            return redirect('login')
    else:
        return render(request, 'login.html')
def signup(request):
    if request.method == 'POST':
        Username = request.POST.get('Username')
        email = request.POST.get('email')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')

        if password1 == password2:

            if User.objects.filter(username=Username).exists():
                messages.info(request, "Username already exists")
                return redirect('signup')

            elif User.objects.filter(email=email).exists():
                messages.info(request, "Email already exists")
                return redirect('signup')

            else:
                user = User.objects.create_user(
                    username=Username,
                    password=password1,
                    email=email
                )
                user.save()

                return redirect('login')

        else:
            messages.info(request, "Password not matching")
            return redirect('signup')

    else:
        return render(request, 'signup.html')

def logout_view(request):
    auth.logout(request)
    return redirect('/')