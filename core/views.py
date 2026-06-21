from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.utils.http import url_has_allowed_host_and_scheme
from .forms import LoginForm, SignUpForm, ProfileForm
from questions.models import Profile

@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect('questions:index')  # ← ИСПРАВЛЕНО
    
    next_url = request.GET.get('next', '')
    form = LoginForm(request.POST or None)
    error = None
    
    if request.method == 'POST' and form.is_valid():
        username = form.cleaned_data['username']
        password = form.cleaned_data['password']
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure()
            ):
                return redirect(next_url)
            return redirect('questions:index')  # ← ИСПРАВЛЕНО
        else:
            error = 'Неверный логин или пароль'
    
    return render(request, 'core/login.html', {
        'form': form,
        'error': error,
        'next': next_url
    })


@require_http_methods(["GET", "POST"])
def signup_view(request):
    if request.user.is_authenticated:
        return redirect('questions:index')  
    
    form = SignUpForm(request.POST or None)
    
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('questions:index') 
    
    return render(request, 'core/signup.html', {'form': form})


@login_required
@require_http_methods(["GET", "POST"])
def profile_view(request):
    Profile.objects.get_or_create(user=request.user)
    
    form = ProfileForm(
        request.POST or None,
        request.FILES or None,
        instance=request.user.profile,
        user=request.user
    )
    
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('core:profile')
    
    return render(request, 'core/profile.html', {'form': form})

@require_http_methods(["GET", "POST"])
def logout_view(request):
    logout(request)
    next_url = request.GET.get('next', request.META.get('HTTP_REFERER', '/'))
    return redirect(next_url)