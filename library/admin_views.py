# member 4


from django.http import HttpResponse

def admin_book_list(request): return HttpResponse("todo")
def book_create(request): return HttpResponse("todo")
def book_edit(request, pk): return HttpResponse("todo")
def book_delete(request, pk): return HttpResponse("todo")