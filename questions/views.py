from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from .models import Question, Tag, User
from .forms import AskForm, AnswerForm


def paginate(request, objects, per_page=5):
    paginator = Paginator(objects, per_page)
    page_num = request.GET.get('page', 1)
    return paginator.get_page(page_num)


def get_sidebar_data():
    return {
        'popular_tags': Tag.objects.all()[:10],
        'best_members': User.objects.all()[:5],
    }


def index(request):
    questions = Question.objects.new().select_related('author').prefetch_related('tags')
    page = paginate(request, questions)
    context = {
        'questions': page,
        'page_obj': page,
    }
    context.update(get_sidebar_data())
    return render(request, 'questions/index.html', context)


def hot(request):
    questions = Question.objects.hot().select_related('author').prefetch_related('tags')
    page = paginate(request, questions)
    context = {
        'questions': page,
        'page_obj': page,
    }
    context.update(get_sidebar_data())
    return render(request, 'questions/hot.html', context)


def tag_questions(request, tag_name):
    tag_obj = get_object_or_404(Tag, name=tag_name)
    questions = Question.objects.filter(tags=tag_obj).select_related('author').prefetch_related('tags')
    page = paginate(request, questions)
    context = {
        'questions': page,
        'page_obj': page,
        'tag_name': tag_name,
    }
    context.update(get_sidebar_data())
    return render(request, 'questions/tag.html', context)


def question_detail(request, pk):
    question = get_object_or_404(
        Question.objects.select_related('author', 'author__profile')
                        .prefetch_related('tags', 'answers__author', 'answers__author__profile'),
        pk=pk
    )
    answers = question.answers.all()
    page = paginate(request, answers, per_page=5)
    
    # Форма ответа
    answer_form = None
    if request.user.is_authenticated:
        if request.method == 'POST':
            answer_form = AnswerForm(request.POST, user=request.user, question=question)
            if answer_form.is_valid():
                answer = answer_form.save()
                # Редирект на страницу с якорем к ответу
                return redirect(f'/question/{pk}/?page={page.number}#answer-{answer.id}')
        else:
            answer_form = AnswerForm(user=request.user, question=question)
    
    context = {
        'question': question,
        'answers': page,
        'page_obj': page,
        'answer_form': answer_form,
    }
    context.update(get_sidebar_data())
    return render(request, 'questions/detail.html', context)


@login_required
def ask(request):
    if request.method == 'POST':
        form = AskForm(request.POST, user=request.user)
        if form.is_valid():
            question = form.save()
            return redirect('question', pk=question.pk)
    else:
        form = AskForm(user=request.user)
    
    context = {'form': form}
    context.update(get_sidebar_data())
    return render(request, 'questions/ask.html', context)