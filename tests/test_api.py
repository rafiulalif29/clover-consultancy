"""Automated tests for the Clover Consultancy Python/Flask backend."""

import tempfile
import unittest
from pathlib import Path

from app import create_app


class CloverApiTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmpdir.name) / "test.db")
        self.app = create_app(
            {
                "TESTING": True,
                "DB_PATH": self.db_path,
                "RATE_LIMIT_MAX": 100,
                "RATE_LIMIT_WINDOW": 60,
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmpdir.cleanup()

    def _register_admin(self, name="Test Admin", email="admin@clover.test", password="Password123!"):
        return self.client.post(
            "/api/admin/register",
            json={
                "name": name,
                "email": email,
                "password": password,
                "confirmPassword": password,
            },
        )

    def _register_customer(
        self,
        name="Sadia Rahman",
        email="sadia@client.test",
        password="ClientPass123!",
        company="Dhaka Ventures",
    ):
        return self.client.post(
            "/api/customer/register",
            json={
                "name": name,
                "email": email,
                "company": company,
                "phone": "+8801700000000",
                "password": password,
                "confirmPassword": password,
            },
        )

    def test_health_and_static_pages(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["backend"], "python-flask")

        for path, snippet in [
            ("/", b"Clover Consultancy"),
            ("/pricing.html", b"Transparent Plans Built For"),
            ("/login.html", b"Access Your Growth"),
            ("/dashboard.html", b"My Consultations"),
            ("/admin.html", b"Create Admin Account"),
        ]:
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200)
            self.assertIn(snippet, resp.data)
            resp.close()

    def test_contact_validation_submission_and_honeypot(self):
        bad = self.client.post("/api/contact", json={"email": "not-an-email"})
        self.assertEqual(bad.status_code, 400)
        self.assertIn("email", bad.get_json()["errors"])

        home_ok = self.client.post(
            "/api/contact",
            json={"name": "Ada Lovelace", "email": "ada@example.com", "message": "Hello"},
        )
        self.assertEqual(home_ok.status_code, 201)

        full_ok = self.client.post(
            "/api/contact",
            json={
                "firstName": "Alan",
                "lastName": "Turing",
                "email": "alan@example.com",
                "phone": "+1 555 0100",
                "company": "Bletchley",
                "companySize": "51-200 employees",
                "location": "London",
                "interest": "Digital Transformation",
                "plan": "Scale Partner",
                "message": "Need strategy support",
            },
        )
        self.assertEqual(full_ok.status_code, 201)

        bot = self.client.post(
            "/api/contact",
            json={"email": "bot@example.com", "website": "https://spam.example"},
        )
        self.assertEqual(bot.status_code, 200)

        self._register_admin()
        msgs = self.client.get("/api/admin/messages").get_json()["items"]
        self.assertEqual(len(msgs), 2)
        self.assertEqual(msgs[0]["name"], "Alan Turing")
        self.assertEqual(msgs[0]["plan"], "Scale Partner")
        self.assertEqual(msgs[0]["totalAmount"], 4800.0)
        self.assertEqual(msgs[0]["dueAmount"], 4800.0)
        self.assertEqual(msgs[0]["paymentStatus"], "unpaid")
        self.assertEqual(msgs[1]["name"], "Ada Lovelace")

    def test_newsletter_validation_and_deduplication(self):
        bad = self.client.post("/api/newsletter", json={"email": "invalid"})
        self.assertEqual(bad.status_code, 400)

        first = self.client.post("/api/newsletter", json={"email": "User@Example.com"})
        self.assertEqual(first.status_code, 201)

        dup = self.client.post("/api/newsletter", json={"email": "user@example.com"})
        self.assertEqual(dup.status_code, 200)

        self._register_admin()
        subs = self.client.get("/api/admin/subscribers").get_json()["items"]
        self.assertEqual(len(subs), 1)
        self.assertEqual(subs[0]["email"], "user@example.com")

    def test_admin_auth_registration_login_logout_and_protection(self):
        self.assertEqual(self.client.get("/api/admin/messages").status_code, 401)
        self.assertEqual(self.client.get("/api/admin/stats").status_code, 401)

        weak = self.client.post(
            "/api/admin/register",
            json={"name": "A", "email": "bad", "password": "123", "confirmPassword": "456"},
        )
        self.assertEqual(weak.status_code, 400)

        reg = self._register_admin("Rafiq Admin", "rafiq@clover.test", "SecretPass123")
        self.assertEqual(reg.status_code, 201)
        reg_body = reg.get_json()
        self.assertTrue(reg_body["ok"])
        self.assertIn("token", reg_body)
        self.assertEqual(reg_body["admin"]["email"], "rafiq@clover.test")

        dup_reg = self._register_admin("Rafiq Two", "rafiq@clover.test", "SecretPass123")
        self.assertEqual(dup_reg.status_code, 409)

        me = self.client.get("/api/admin/me")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.get_json()["admin"]["name"], "Rafiq Admin")

        out = self.client.post("/api/admin/logout")
        self.assertEqual(out.status_code, 200)
        self.assertEqual(self.client.get("/api/admin/me").status_code, 401)

        bad_login = self.client.post(
            "/api/admin/login",
            json={"email": "rafiq@clover.test", "password": "wrong-password"},
        )
        self.assertEqual(bad_login.status_code, 401)

        ok_login = self.client.post(
            "/api/admin/login",
            json={"email": "rafiq@clover.test", "password": "SecretPass123"},
        )
        self.assertEqual(ok_login.status_code, 200)
        self.assertEqual(self.client.get("/api/admin/me").status_code, 200)

        admins = self.client.get("/api/admin/admins").get_json()["items"]
        self.assertEqual(len(admins), 1)
        self.assertNotIn("password_hash", admins[0])

    def test_customer_auth_profile_password_and_end_to_end_consultations(self):
        # Unauthenticated customer dashboard blocked
        self.assertEqual(self.client.get("/api/customer/dashboard").status_code, 401)

        # Prior public contact inquiry with same email links automatically on registration
        self.client.post(
            "/api/contact",
            json={"name": "Sadia Rahman", "email": "sadia@client.test", "message": "Initial contact form message"},
        )

        # Register customer
        reg = self._register_customer()
        self.assertEqual(reg.status_code, 201)
        self.assertEqual(reg.get_json()["customer"]["company"], "Dhaka Ventures")

        # Duplicate customer rejected
        self.assertEqual(self._register_customer().status_code, 409)

        # Customer cannot access admin routes
        self.assertEqual(self.client.get("/api/admin/messages").status_code, 401)

        # Booking without package is rejected
        no_plan = self.client.post(
            "/api/customer/consultations",
            json={
                "title": "Missing Package",
                "interest": "Digital Transformation",
                "message": "Trying to book without choosing a package.",
            },
        )
        self.assertEqual(no_plan.status_code, 400)
        self.assertIn("plan", no_plan.get_json()["errors"])

        # Customer books a new consultation with a selected plan (unpaid initially)
        book = self.client.post(
            "/api/customer/consultations",
            json={
                "title": "Q4 Digital Transformation",
                "interest": "Digital Transformation",
                "plan": "Scale Partner ($4,800/mo)",
                "preferredDate": "2026-12-15",
                "message": "Looking to modernize our CRM and marketing automation.",
            },
        )
        self.assertEqual(book.status_code, 201)
        created_item = book.get_json()["item"]
        created_id = created_item["id"]
        self.assertEqual(created_item["totalAmount"], 4800.0)
        self.assertEqual(created_item["paidAmount"], 0.0)
        self.assertEqual(created_item["dueAmount"], 4800.0)
        self.assertEqual(created_item["paymentStatus"], "unpaid")

        # bKash requires mobile number
        no_mob = self.client.post(
            f"/api/customer/consultations/{created_id}/pay",
            json={"amount": 1800, "paymentMethod": "bKash"},
        )
        self.assertEqual(no_mob.status_code, 400)

        # Customer pays partial amount via bKash with mobile number
        sync_before = self.client.get("/api/customer/sync").get_json()["version"]
        partial_pay = self.client.post(
            f"/api/customer/consultations/{created_id}/pay",
            json={"amount": 1800, "paymentMethod": "bKash", "paymentAccount": "01712345678", "paymentRef": "TRX1001"},
        )
        self.assertEqual(partial_pay.status_code, 200)
        p_item = partial_pay.get_json()["item"]
        self.assertEqual(p_item["paidAmount"], 1800.0)
        self.assertEqual(p_item["dueAmount"], 3000.0)
        self.assertEqual(p_item["paymentStatus"], "partial")
        self.assertEqual(p_item["paymentMethod"], "bKash")
        self.assertEqual(p_item["paymentAccount"], "01712345678")
        self.assertEqual(p_item["paymentRef"], "TRX1001")
        self.assertNotEqual(self.client.get("/api/customer/sync").get_json()["version"], sync_before)

        # Overpayment rejected
        over_pay = self.client.post(
            f"/api/customer/consultations/{created_id}/pay",
            json={"amount": 5000, "paymentMethod": "Nagad", "paymentAccount": "01812345678"},
        )
        self.assertEqual(over_pay.status_code, 400)

        # Card payment requires valid card number and masks it
        bad_card = self.client.post(
            f"/api/customer/consultations/{created_id}/pay",
            json={"amount": 3000, "paymentMethod": "Card (Visa/Mastercard)", "paymentAccount": "1234"},
        )
        self.assertEqual(bad_card.status_code, 400)

        # Dashboard shows both inquiries and accurate billing summary
        dash = self.client.get("/api/customer/dashboard").get_json()
        self.assertEqual(dash["stats"]["total"], 2)
        self.assertEqual(dash["stats"]["new"], 2)
        self.assertEqual(dash["stats"]["billingTotal"], 4800.0)
        self.assertEqual(dash["stats"]["billingPaid"], 1800.0)
        self.assertEqual(dash["stats"]["billingDue"], 3000.0)

        # Customer settles remaining due via Card
        final_pay = self.client.post(
            f"/api/customer/consultations/{created_id}/pay",
            json={
                "amount": 3000,
                "paymentMethod": "Card (Visa/Mastercard)",
                "paymentAccount": "4242 4242 4242 4242",
                "paymentRef": "CARD77",
            },
        )
        self.assertEqual(final_pay.status_code, 200)
        self.assertEqual(final_pay.get_json()["item"]["paymentStatus"], "paid")
        self.assertEqual(final_pay.get_json()["item"]["dueAmount"], 0.0)
        self.assertEqual(final_pay.get_json()["item"]["paymentAccount"], "Card •••• 4242")

        # Admin signs in, sees customer list, schedules consultation, and leaves advisor note
        admin_client = self.app.test_client()
        admin_client.post(
            "/api/admin/register",
            json={"name": "Advisor", "email": "adv@clover.test", "password": "Password123!"},
        )
        custs = admin_client.get("/api/admin/customers").get_json()["items"]
        self.assertEqual(len(custs), 1)
        self.assertEqual(custs[0]["email"], "sadia@client.test")

        adm_sync_before = admin_client.get("/api/admin/sync").get_json()["version"]
        patch_res = admin_client.patch(
            f"/api/admin/messages/{created_id}",
            json={
                "status": "scheduled",
                "adminNote": "Confirmed for Dec 15 at 10:00 AM.",
                "totalAmount": 5000,
                "paidAmount": 4800,
                "paymentMethod": "Bank Transfer",
            },
        )
        self.assertEqual(patch_res.status_code, 200)
        self.assertEqual(patch_res.get_json()["item"]["dueAmount"], 200.0)
        self.assertEqual(patch_res.get_json()["item"]["paymentStatus"], "partial")
        self.assertNotEqual(admin_client.get("/api/admin/sync").get_json()["version"], adm_sync_before)

        adm_stats = admin_client.get("/api/admin/stats").get_json()["stats"]
        self.assertEqual(adm_stats["billingTotal"], 5000.0)
        self.assertEqual(adm_stats["billingPaid"], 4800.0)
        self.assertEqual(adm_stats["billingDue"], 200.0)

        # Customer immediately sees scheduled status and advisor note
        dash_after = self.client.get("/api/customer/dashboard").get_json()
        self.assertEqual(dash_after["stats"]["scheduled"], 1)
        updated_item = [i for i in dash_after["consultations"] if i["id"] == created_id][0]
        self.assertEqual(updated_item["status"], "scheduled")
        self.assertEqual(updated_item["adminNote"], "Confirmed for Dec 15 at 10:00 AM.")

        # Admin cancels the scheduled consultation
        cancel_res = admin_client.patch(
            f"/api/admin/messages/{created_id}",
            json={"status": "cancelled"},
        )
        self.assertEqual(cancel_res.status_code, 200)
        self.assertEqual(cancel_res.get_json()["item"]["status"], "cancelled")
        dash_cancelled = self.client.get("/api/customer/dashboard").get_json()
        self.assertEqual(dash_cancelled["stats"]["scheduled"], 0)
        self.assertEqual(dash_cancelled["stats"]["cancelled"], 1)

        # Customer updates profile & password
        prof = self.client.patch(
            "/api/customer/profile",
            json={
                "name": "Sadia R.",
                "phone": "+8801711111111",
                "company": "Dhaka Ventures Ltd",
                "companySize": "51-200 employees",
                "location": "Dhaka",
            },
        )
        self.assertEqual(prof.status_code, 200)
        self.assertEqual(prof.get_json()["customer"]["company"], "Dhaka Ventures Ltd")

        pw_ok = self.client.post(
            "/api/customer/password",
            json={
                "currentPassword": "ClientPass123!",
                "password": "NewClientPass456!",
                "confirmPassword": "NewClientPass456!",
            },
        )
        self.assertEqual(pw_ok.status_code, 200)

        # Logout and log back in with new password
        self.client.post("/api/customer/logout")
        self.assertEqual(self.client.get("/api/customer/me").status_code, 401)
        self.assertEqual(
            self.client.post(
                "/api/customer/login",
                json={"email": "sadia@client.test", "password": "NewClientPass456!"},
            ).status_code,
            200,
        )

    def test_admin_manage_messages_and_subscribers(self):
        self.client.post("/api/contact", json={"name": "Client One", "email": "c1@example.com", "message": "Hi"})
        self.client.post("/api/newsletter", json={"email": "news@example.com"})
        self._register_admin()

        stats = self.client.get("/api/admin/stats").get_json()["stats"]
        self.assertEqual(stats["messagesTotal"], 1)
        self.assertEqual(stats["messagesNew"], 1)
        self.assertEqual(stats["subscribersTotal"], 1)
        self.assertEqual(stats["adminsTotal"], 1)

        msgs = self.client.get("/api/admin/messages").get_json()["items"]
        msg_id = msgs[0]["id"]

        patch = self.client.patch(f"/api/admin/messages/{msg_id}", json={"status": "resolved"})
        self.assertEqual(patch.status_code, 200)
        self.assertEqual(patch.get_json()["item"]["status"], "resolved")

        filtered = self.client.get("/api/admin/messages?status=resolved").get_json()["items"]
        self.assertEqual(len(filtered), 1)

        delete_msg = self.client.delete(f"/api/admin/messages/{msg_id}")
        self.assertEqual(delete_msg.status_code, 200)
        self.assertEqual(len(self.client.get("/api/admin/messages").get_json()["items"]), 0)

        subs = self.client.get("/api/admin/subscribers").get_json()["items"]
        delete_sub = self.client.delete(f"/api/admin/subscribers/{subs[0]['id']}")
        self.assertEqual(delete_sub.status_code, 200)
        self.assertEqual(len(self.client.get("/api/admin/subscribers").get_json()["items"]), 0)

    def test_rate_limiting(self):
        limited_app = create_app(
            {"TESTING": True, "DB_PATH": self.db_path, "RATE_LIMIT_MAX": 2, "RATE_LIMIT_WINDOW": 60}
        )
        c = limited_app.test_client()
        self.assertEqual(c.post("/api/newsletter", json={"email": "a@example.com"}).status_code, 201)
        self.assertEqual(c.post("/api/newsletter", json={"email": "b@example.com"}).status_code, 201)
        self.assertEqual(c.post("/api/newsletter", json={"email": "c@example.com"}).status_code, 429)

    def test_cms_content_and_admin_blog_publishing(self):
        svcs = self.client.get("/api/content/services").get_json()["items"]
        self.assertEqual(len(svcs), 6)
        self.assertEqual(len({s["title"] for s in svcs}), 6)

        svc = self.client.get("/api/content/services/marketing-consulting").get_json()["item"]
        self.assertEqual(svc["title"], "Marketing Consulting")

        cases = self.client.get("/api/content/case-studies").get_json()["items"]
        self.assertEqual(len(cases), 6)
        fintech = self.client.get("/api/content/case-studies?category=FinTech").get_json()["items"]
        self.assertEqual(len(fintech), 1)
        self.assertEqual(fintech[0]["client"], "Kestrel FinTech")

        posts = self.client.get("/api/content/blog").get_json()["items"]
        self.assertEqual(len(posts), 6)

        # Admin publishes and deletes a blog post
        self._register_admin()
        created = self.client.post(
            "/api/admin/blog",
            json={
                "title": "Enterprise Strategy 2027",
                "category": "Business Strategy",
                "body": "A clear framework for scaling multi-region consulting operations cleanly.",
            },
        )
        self.assertEqual(created.status_code, 201)
        post = created.get_json()["item"]
        detail = self.client.get(f"/api/content/blog/{post['slug']}").get_json()["item"]
        self.assertEqual(detail["title"], "Enterprise Strategy 2027")

        deleted = self.client.delete(f"/api/admin/blog/{post['id']}")
        self.assertEqual(deleted.status_code, 200)

        # Admin manages pricing plans (create, modify, book with modified plan, delete)
        plans = self.client.get("/api/content/plans").get_json()["items"]
        self.assertEqual(len(plans), 3)

        new_plan = self.client.post(
            "/api/admin/plans",
            json={
                "name": "VIP Accelerator",
                "badge": "New",
                "description": "Dedicated executive growth coaching.",
                "monthlyPrice": 3200,
                "features": ["Weekly 1-on-1", "KPI Dashboard"],
            },
        )
        self.assertEqual(new_plan.status_code, 201)
        plan_item = new_plan.get_json()["item"]
        self.assertEqual(plan_item["quarterlyPrice"], 2720.0)

        mod_plan = self.client.patch(
            f"/api/admin/plans/{plan_item['id']}",
            json={"monthlyPrice": 3500, "badge": "Updated"},
        )
        self.assertEqual(mod_plan.status_code, 200)
        self.assertEqual(mod_plan.get_json()["item"]["monthlyPrice"], 3500.0)

        contact_new = self.client.post(
            "/api/contact",
            json={"name": "Nadia", "email": "nadia@example.com", "plan": "VIP Accelerator"},
        )
        self.assertEqual(contact_new.status_code, 201)
        all_msgs = self.client.get("/api/admin/messages").get_json()["items"]
        self.assertEqual(all_msgs[0]["totalAmount"], 3500.0)

        del_plan = self.client.delete(f"/api/admin/plans/{plan_item['id']}")
        self.assertEqual(del_plan.status_code, 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
