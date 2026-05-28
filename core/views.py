from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods, require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from django.conf import settings
from questions.models import Profile  # ← ИМПОРТ ДОБАВЛЕН
from .forms import LoginForm, SignUpForm, ProfileForm

@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect('questions:index')
    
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
            return redirect('questions:index')  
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
    # ИСПРАВЛЕНО: вызываем через класс Profile, а не через экземпляр
    profile, created = Profile.objects.get_or_create(user=request.user)
    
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

@require_POST
def logout_view(request):
    logout(request)
    next_url = request.POST.get('next', '/')
    
    if not url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure()
    ):
        next_url = '/'
        
    return redirect(next_url)

@login_required
@require_POST
def like_question_ajax(request, pk):
    question = get_object_or_404(Question, pk=pk)
    
    like, created = QuestionLike.objects.get_or_create(user=request.user, question=question)
    
    if not created:
        like.delete()
        question.rating -= 1
        is_liked = False
    else:
        question.rating += 1
        is_liked = True
        
    question.save()
    
    return JsonResponse({
        'status': 'ok',
        'rating': question.rating,
        'is_liked': is_liked
    })

@login_required
@require_POST
def like_answer_ajax(request, pk):
    answer = get_object_or_404(Answer, pk=pk)
    
    like, created = AnswerLike.objects.get_or_create(user=request.user, answer=answer)
    
    if not created:
        like.delete()
        answer.rating -= 1
        is_liked = False
    else:
        answer.rating += 1
        is_liked = True
        
    answer.save()
    
    return JsonResponse({
        'status': 'ok',
        'rating': answer.rating,
        'is_liked': is_liked
    })

@login_required
@require_POST
def mark_correct_ajax(request, pk):
    answer = get_object_or_404(Answer, pk=pk)
    question = answer.question
    
    if question.author != request.user:
        return JsonResponse({
            'status': 'error', 
            'message': 'Только автор вопроса может выбрать правильный ответ'
        }, status=403)
    
    Answer.objects.filter(question=question).update(is_correct=False)
    
    answer.is_correct = True
    answer.save()
    
    return JsonResponse({
        'status': 'ok', 
        'answer_id': answer.id
    })