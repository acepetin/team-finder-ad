import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Project, Skill

User = get_user_model()

TEMP_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class ProjectsTestCase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.owner = User.objects.create_user(
            email="owner@mail.ru", password="password", name="Анна", surname="Автор"
        )
        self.other = User.objects.create_user(
            email="other@mail.ru", password="password", name="Борис", surname="Другой"
        )
        self.python = Skill.objects.create(name="Python")
        self.django = Skill.objects.create(name="Django")
        self.project = Project.objects.create(name="Проект", owner=self.owner, status="open")
        self.project.participants.add(self.owner)
        self.project.skills.add(self.python)

    def test_root_redirects_to_list(self):
        response = self.client.get("/")
        self.assertRedirects(response, reverse("projects:list"))

    def test_project_list_ordered_and_context(self):
        newer = Project.objects.create(name="Новый", owner=self.other, status="open")
        response = self.client.get(reverse("projects:list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["projects"]), [newer, self.project])
        self.assertEqual(list(response.context["all_skills"]), ["Django", "Python"])

    def test_project_list_filter_by_skill(self):
        Project.objects.create(name="Без навыков", owner=self.other, status="open")
        response = self.client.get(reverse("projects:list"), {"skill": "Python"})
        self.assertEqual(list(response.context["projects"]), [self.project])
        self.assertEqual(response.context["active_skill"], "Python")

    def test_project_list_pagination(self):
        for i in range(13):
            Project.objects.create(name=f"P{i}", owner=self.owner, status="open")
        response = self.client.get(reverse("projects:list"))
        self.assertEqual(len(response.context["page_obj"]), 12)

    def test_project_details(self):
        response = self.client.get(reverse("projects:details", args=[self.project.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "projects/project-details.html")
        self.assertEqual(response.context["project"], self.project)

    def test_create_project(self):
        self.client.force_login(self.other)
        response = self.client.post(
            reverse("projects:create"),
            {
                "name": "Мой проект",
                "description": "Описание",
                "github_url": "https://github.com/user/repo",
                "status": "open",
            },
        )
        project = Project.objects.get(name="Мой проект")
        self.assertRedirects(response, reverse("projects:details", args=[project.id]))
        self.assertEqual(project.owner, self.other)
        self.assertIn(self.other, project.participants.all())

    def test_create_project_get_context(self):
        self.client.force_login(self.other)
        response = self.client.get(reverse("projects:create"))
        self.assertFalse(response.context["is_edit"])

    def test_create_project_invalid_github(self):
        self.client.force_login(self.other)
        response = self.client.post(
            reverse("projects:create"),
            {"name": "X", "github_url": "https://example.com/repo", "status": "open"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("github_url", response.context["form"].errors)

    def test_edit_project(self):
        self.client.force_login(self.owner)
        url = reverse("projects:edit", args=[self.project.id])
        response = self.client.get(url)
        self.assertTrue(response.context["is_edit"])
        self.assertEqual(response.context["form"].initial["name"], "Проект")
        response = self.client.post(url, {"name": "Новое имя", "status": "closed"})
        self.assertRedirects(response, reverse("projects:details", args=[self.project.id]))
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, "Новое имя")
        self.assertEqual(self.project.status, "closed")

    def test_edit_project_forbidden_for_other(self):
        self.client.force_login(self.other)
        response = self.client.get(reverse("projects:edit", args=[self.project.id]))
        self.assertEqual(response.status_code, 403)

    def test_complete_project(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("projects:complete", args=[self.project.id]))
        self.assertEqual(response.json(), {"status": "ok", "project_status": "closed"})
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "closed")

    def test_complete_project_forbidden_for_other(self):
        self.client.force_login(self.other)
        response = self.client.post(reverse("projects:complete", args=[self.project.id]))
        self.assertEqual(response.status_code, 403)

    def test_toggle_participate(self):
        self.client.force_login(self.other)
        url = reverse("projects:toggle_participate", args=[self.project.id])
        self.assertTrue(self.client.post(url).json()["participant"])
        self.assertIn(self.other, self.project.participants.all())
        self.assertFalse(self.client.post(url).json()["participant"])
        self.assertNotIn(self.other, self.project.participants.all())

    def test_toggle_participate_anonymous(self):
        response = self.client.post(
            reverse("projects:toggle_participate", args=[self.project.id])
        )
        self.assertEqual(response.status_code, 403)

    def test_skills_autocomplete(self):
        for i in range(12):
            Skill.objects.create(name=f"Py{i:02d}")
        response = self.client.get(reverse("projects:skills"), {"q": "py"})
        data = response.json()
        self.assertEqual(len(data), 10)
        names = [item["name"] for item in data]
        self.assertEqual(names, sorted(names))
        self.assertTrue(all(name.lower().startswith("py") for name in names))
        self.assertEqual(set(data[0]), {"id", "name"})

    def test_add_existing_skill_by_id(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("projects:add_skill", args=[self.project.id]),
            {"skill_id": self.django.id},
            content_type="application/json",
        )
        data = response.json()
        self.assertEqual(data["skill_id"], self.django.id)
        self.assertFalse(data["created"])
        self.assertTrue(data["added"])
        self.assertIn(self.django, self.project.skills.all())

    def test_add_new_skill_by_name(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("projects:add_skill", args=[self.project.id]),
            {"name": "Docker"},
            content_type="application/json",
        )
        data = response.json()
        skill = Skill.objects.get(name="Docker")
        self.assertEqual(data["skill_id"], skill.id)
        self.assertTrue(data["created"])
        self.assertTrue(data["added"])

    def test_add_skill_already_in_project(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("projects:add_skill", args=[self.project.id]),
            {"skill_id": self.python.id},
            content_type="application/json",
        )
        data = response.json()
        self.assertFalse(data["created"])
        self.assertFalse(data["added"])

    def test_add_skill_forbidden_for_other(self):
        self.client.force_login(self.other)
        response = self.client.post(
            reverse("projects:add_skill", args=[self.project.id]),
            {"name": "Go"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Skill.objects.filter(name="Go").exists())

    def test_remove_skill(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("projects:remove_skill", args=[self.project.id, self.python.id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(self.python, self.project.skills.all())
        self.assertTrue(Skill.objects.filter(pk=self.python.id).exists())

    def test_remove_skill_not_in_project(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("projects:remove_skill", args=[self.project.id, self.django.id])
        )
        self.assertEqual(response.status_code, 400)

    def test_remove_skill_forbidden_for_other(self):
        self.client.force_login(self.other)
        response = self.client.post(
            reverse("projects:remove_skill", args=[self.project.id, self.python.id])
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn(self.python, self.project.skills.all())
