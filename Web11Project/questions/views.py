from django.shortcuts import render


QUESTIONS = [
    {
        "id":i,
        "title":f'Question title {i}',
        "task":f'Text{i}'
    }
    for i in range(30)
]

def index(request):
    return render(request, "core/index.html", context = {'questions': QUESTIONS})

# Create your views here.
