import json
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from .forms import ProjectForm
from .models import Project, Skill


def index(request):
    return redirect("projects:list")


def project_list(request):
    projects = Project.objects.select_related("owner").order_by("-created_at")
    active_skill = request.GET.get("skill")
    if active_skill:
        projects = projects.filter(skills__name=active_skill)

    page_obj = Paginator(projects, 12).get_page(request.GET.get("page"))
    context = {
        "projects": projects,
        "all_skills": Skill.objects.order_by("name").values_list("name", flat=True),
        "active_skill": active_skill,
        "page_obj": page_obj,
        "query_prefix": urlencode({"skill": active_skill}) + "&" if active_skill else "",
    }
    return render(request, "projects/project_list.html", context)


@ensure_csrf_cookie
def project_details(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    return render(request, "projects/project-details.html", {"project": project})


@login_required
def create_project(request):
    form = ProjectForm(request.POST or None)
    if form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        project.participants.add(request.user)
        return redirect("projects:details", project_id=project.id)
    return render(request, "projects/create-project.html", {"form": form, "is_edit": False})


@login_required
def edit_project(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner != request.user:
        raise PermissionDenied
    form = ProjectForm(request.POST or None, instance=project)
    if form.is_valid():
        form.save()
        return redirect("projects:details", project_id=project.id)
    return render(request, "projects/create-project.html", {"form": form, "is_edit": True})


@require_POST
def complete_project(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner != request.user or project.status != "open":
        return JsonResponse({"status": "error"}, status=403)
    project.status = "closed"
    project.save()
    return JsonResponse({"status": "ok", "project_status": "closed"})


@require_POST
def toggle_participate(request, project_id):
    if not request.user.is_authenticated:
        return JsonResponse({"status": "error"}, status=403)
    project = get_object_or_404(Project, pk=project_id)
    if project.participants.filter(pk=request.user.pk).exists():
        project.participants.remove(request.user)
        participant = False
    else:
        project.participants.add(request.user)
        participant = True
    return JsonResponse({"status": "ok", "participant": participant})


def skills_autocomplete(request):
    query = request.GET.get("q", "")
    skills = Skill.objects.filter(name__istartswith=query).order_by("name").values("id", "name")
    return JsonResponse(list(skills[:10]), safe=False)


@require_POST
def add_skill(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner != request.user:
        return JsonResponse({"status": "error"}, status=403)

    data = json.loads(request.body)
    if data.get("skill_id"):
        skill = get_object_or_404(Skill, pk=data["skill_id"])
        created = False
    elif data.get("name"):
        skill, created = Skill.objects.get_or_create(name=data["name"].strip())
    else:
        return JsonResponse({"status": "error"}, status=400)

    added = not project.skills.filter(pk=skill.pk).exists()
    project.skills.add(skill)
    return JsonResponse(
        {
            "skill_id": skill.id,
            "created": created,
            "added": added,
            "id": skill.id,
            "name": skill.name,
        }
    )


@require_POST
def remove_skill(request, project_id, skill_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner != request.user:
        return JsonResponse({"status": "error"}, status=403)
    skill = get_object_or_404(Skill, pk=skill_id)
    if not project.skills.filter(pk=skill.pk).exists():
        return JsonResponse({"status": "error"}, status=400)
    project.skills.remove(skill)
    return JsonResponse({"status": "ok"})
