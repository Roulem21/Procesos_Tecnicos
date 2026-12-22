from django.shortcuts import render
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.contrib.auth.decorators import login_required
from .models import Autor, Material

# Create your views here.
@login_required
@require_POST
def crear_material_popup(request):
    titulo = request.POST.get('titulo', '').strip()
    tipo_material_id = request.POST.get('tipo_material')
    autores_ids = request.POST.getlist('autores')  # ManyToManyField

    if not titulo:
        return JsonResponse({'ok': False, 'error': 'El título es obligatorio.'}, status=400)
    if not tipo_material_id:
        return JsonResponse({'ok': False, 'error': 'Debe seleccionar un tipo de material.'}, status=400)

    try:
        material = Material.objects.create(
            titulo=titulo,
            tipo_material_id=tipo_material_id,
            anio=request.POST.get('anio') or None,
            estado=request.POST.get('estado') or Material.EstadoLlegada.ACEPTADO,
            procedencia=request.POST.get('procedencia', '').strip() or None,
            observaciones=request.POST.get('observaciones', '').strip() or None,
        )
        if autores_ids:
            material.autores.set(autores_ids)

        return JsonResponse({
            'ok': True,
            'id': material.id,
            'texto': str(material),
        })
    except Exception as e:
        return JsonResponse({'ok': False, 'error': str(e)}, status=400)

@login_required
@require_GET
def buscar_autores(request):
    q = request.GET.get('q', '').strip()
    autores = Autor.objects.all()
    if q:
        autores = autores.filter(
            Q(apellidos__icontains=q) | Q(nombres__icontains=q)
        )
    autores = autores.order_by('apellidos', 'nombres')[:15]
    data = [{'id': a.id, 'texto': str(a)} for a in autores]
    return JsonResponse({'resultados': data})


@login_required
@require_POST
def crear_autor_popup(request):
    tipo_autor = request.POST.get('tipo_autor', Autor.TipoAutor.PERSONAL)
    apellidos = request.POST.get('apellidos', '').strip()
    nombres = request.POST.get('nombres', '').strip() or None

    if not apellidos:
        return JsonResponse({'ok': False, 'error': 'Apellidos / Nombre Institucional es obligatorio.'}, status=400)

    autor = Autor.objects.create(
        tipo_autor=tipo_autor,
        apellidos=apellidos,
        nombres=nombres,
    )
    return JsonResponse({
        'ok': True,
        'id': autor.id,
        'texto': str(autor),
    })