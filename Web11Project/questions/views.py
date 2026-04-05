from django.shortcuts import render
from django.http import HttpResponse
from django.core.paginator import Paginator

QUESTIONS = [
    {
        "id":i,
        "title":f'Question title {i}',
        "task":f'Text{i}'
    }
    for i in range(30)
]

def index(request):
    page_number = request.GET.get('page', 1)

    page = Paginator(QUESTIONS, 5)
    page_obj = page.page(page_number)

    return render(request, "questions/index.html", context = {'questions': page_obj.object_list, 'page_obj': page_obj})

def ask(request):
    return render(request, "questions/ask.html")


# Create your views here.
