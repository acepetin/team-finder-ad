import json
from http import HTTPStatus
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from team_finder.constants import (
    PROJECT_STATUS_CLOSED,
    PROJECT_STATUS_OPEN,
    PROJECTS_PER_PAGE,
    SKILL_SUGGESTIONS_LIMIT,
)
from team_finder.service import paginate

from .forms import ProjectForm
from .models import Project, Skill


def index(request):
    return redirect("projects:list")


def project_list(request):
    projects = Project.objects.select_related("owner").order_by("-created_at")
    active_skill = request.GET.get("skill")
    if active_skill:
        projects = projects.filter(skills__name=active_skill)

    page_obj = paginate(request, projects, PROJECTS_PER_PAGE)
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
    if project.owner != request.user or project.status != PROJECT_STATUS_OPEN:
        return JsonResponse({"status": "error"}, status=HTTPStatus.FORBIDDEN)
    project.status = PROJECT_STATUS_CLOSED
    project.save()
    return JsonResponse({"status": "ok", "project_status": project.status})


@require_POST
def toggle_participate(request, project_id):
    if not request.user.is_authenticated:
        return JsonResponse({"status": "error"}, status=HTTPStatus.FORBIDDEN)
    project = get_object_or_404(Project, pk=project_id)
    if is_participant := project.participants.filter(pk=request.user.pk).exists():
        project.participants.remove(request.user)
    else:
        project.participants.add(request.user)
    return JsonResponse({"status": "ok", "participant": not is_participant})


def skills_autocomplete(request):
    query = request.GET.get("q", "")
    skills = Skill.objects.filter(name__istartswith=query).order_by("name").values("id", "name")
    return JsonResponse(list(skills[:SKILL_SUGGESTIONS_LIMIT]), safe=False)


@require_POST
def add_skill(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner != request.user:
        return JsonResponse({"status": "error"}, status=HTTPStatus.FORBIDDEN)

    data = json.loads(request.body)
    if data.get("skill_id"):
        skill = get_object_or_404(Skill, pk=data["skill_id"])
        created = False
    elif data.get("name"):
        skill, created = Skill.objects.get_or_create(name=data["name"].strip())
    else:
        return JsonResponse({"status": "error"}, status=HTTPStatus.BAD_REQUEST)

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
        return JsonResponse({"status": "error"}, status=HTTPStatus.FORBIDDEN)
    skill = get_object_or_404(Skill, pk=skill_id)
    if not project.skills.filter(pk=skill.pk).exists():
        return JsonResponse({"status": "error"}, status=HTTPStatus.BAD_REQUEST)
    project.skills.remove(skill)
    return JsonResponse({"status": "ok"})
