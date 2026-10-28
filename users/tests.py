import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

User = get_user_model()

TEMP_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class UsersTestCase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = User.objects.create_user(
            email="maria@yandex.ru", password="password", name="Мария", surname="Иванова"
        )
        self.other = User.objects.create_user(
            email="ivan@yandex.ru",
            password="password",
            name="Иван",
            surname="Петров",
            phone="+79990000000",
        )

    def test_avatar_generated_on_create(self):
        self.assertTrue(self.user.avatar)
        self.assertTrue(self.user.avatar.name.startswith("avatars/avatar_"))

    def test_register_logs_in_and_redirects(self):
        response = self.client.post(
            reverse("users:register"),
            {
                "name": "Олег",
                "surname": "Смирнов",
                "email": "oleg@mail.ru",
                "password": "pass12345",
            },
        )
        self.assertRedirects(response, reverse("projects:list"))
        user = User.objects.get(email="oleg@mail.ru")
        self.assertTrue(user.check_password("pass12345"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.id)

    def test_register_invalid_rerenders_form(self):
        response = self.client.post(
            reverse("users:register"),
            {"name": "Олег", "surname": "Смирнов", "email": "maria@yandex.ru", "password": "x"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/register.html")
        self.assertTrue(response.context["form"].errors)

    def test_login_success(self):
        response = self.client.post(
            reverse("users:login"), {"email": "maria@yandex.ru", "password": "password"}
        )
        self.assertRedirects(response, reverse("projects:list"))

    def test_login_wrong_password(self):
        response = self.client.post(
            reverse("users:login"), {"email": "maria@yandex.ru", "password": "wrong"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Неверный имейл или пароль", response.context["form"].non_field_errors())

    def test_logout(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("users:logout"))
        self.assertRedirects(response, reverse("projects:list"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_user_details(self):
        response = self.client.get(reverse("users:details", args=[self.user.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/user-details.html")
        self.assertEqual(response.context["user"], self.user)

    def test_participants_ordered_by_id(self):
        response = self.client.get(reverse("users:list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["participants"]), [self.user, self.other])

    def _profile_data(self, **kwargs):
        data = {
            "name": "Мария",
            "surname": "Иванова",
            "about": "О себе",
            "phone": "89991112233",
            "github_url": "https://github.com/maria",
        }
        data.update(kwargs)
        return data

    def test_edit_profile_requires_login(self):
        response = self.client.get(reverse("users:edit_profile"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("users:login"), response.url)

    def test_edit_profile_success_normalizes_phone(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("users:edit_profile"), self._profile_data())
        self.assertRedirects(response, reverse("users:details", args=[self.user.id]))
        self.user.refresh_from_db()
        self.assertEqual(self.user.phone, "+79991112233")

    def test_edit_profile_invalid_phone(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("users:edit_profile"), self._profile_data(phone="123"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("phone", response.context["form"].errors)

    def test_edit_profile_duplicate_phone_in_other_format(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("users:edit_profile"), self._profile_data(phone="89990000000")
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("phone", response.context["form"].errors)

    def test_edit_profile_github_must_be_github(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("users:edit_profile"), self._profile_data(github_url="https://gitlab.com/maria")
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("github_url", response.context["form"].errors)

    def test_change_password(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("users:change_password"),
            {
                "old_password": "password",
                "new_password1": "new-pass-123",
                "new_password2": "new-pass-123",
            },
        )
        self.assertRedirects(response, reverse("users:details", args=[self.user.id]))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("new-pass-123"))

    def test_change_password_wrong_old(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("users:change_password"),
            {"old_password": "wrong", "new_password1": "a1b2c3d4", "new_password2": "a1b2c3d4"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("old_password", response.context["form"].errors)
