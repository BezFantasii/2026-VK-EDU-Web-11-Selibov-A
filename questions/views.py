from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from .models import Answer, Question, Tag, User
from .forms import AskForm, AnswerForm
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import QuestionLike, AnswerLike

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
    questions = Question.objects.new().with_optimizations()
    page = paginate(request, questions)
    context = {'questions': page, 'page_obj': page}
    context.update(get_sidebar_data())
    return render(request, 'questions/index.html', context)

def hot(request):
    questions = Question.objects.hot().with_optimizations()
    page = paginate(request, questions)
    context = {'questions': page, 'page_obj': page}
    context.update(get_sidebar_data())
    return render(request, 'questions/hot.html', context)

def tag_questions(request, tag_name):
    tag_obj = get_object_or_404(Tag, name=tag_name)
    questions = Question.objects.by_tag(tag_obj).with_optimizations()
    page = paginate(request, questions)
    context = {'questions': page, 'page_obj': page, 'tag_name': tag_name}
    context.update(get_sidebar_data())
    return render(request, 'questions/tag.html', context)

def question_detail(request, pk):
    question = get_object_or_404(
        Question.objects.select_related('author', 'author__profile')
                        .prefetch_related('tags', 'answers__author', 'answers__author__profile'),
        pk=pk
    )
    answers = question.answers.all()
    
    answer_form = None
    if request.user.is_authenticated:
        if request.method == 'POST':
            answer_form = AnswerForm(request.POST, user=request.user, question=question)
            if answer_form.is_valid():
                answer = answer_form.save()
                total_answers = question.answers.count()
                per_page = 5
                answer_page = (total_answers - 1) // per_page + 1
                return redirect(f'{question.get_absolute_url()}?page={answer_page}#answer-{answer.id}')
        else:
            answer_form = AnswerForm(user=request.user, question=question)
    
    page = paginate(request, answers, per_page=5)
    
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
    return JsonResponse({'status': 'ok', 'rating': question.rating, 'is_liked': is_liked})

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
    return JsonResponse({'status': 'ok', 'rating': answer.rating, 'is_liked': is_liked})

@login_required
@require_POST
def mark_correct_ajax(request, pk):
    answer = get_object_or_404(Answer, pk=pk)
    question = answer.question
    if question.author != request.user:
        return JsonResponse({'status': 'error', 'message': 'Только автор вопроса может выбрать правильный ответ'}, status=403)
    Answer.objects.filter(question=question).update(is_correct=False)
    answer.is_correct = True
    answer.save()
    return JsonResponse({'status': 'ok', 'answer_id': answer.id})