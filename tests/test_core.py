import unittest

from agent.core import analyze_jd, generate_application_pack


class CoreTests(unittest.TestCase):
    def test_analyze_jd_extracts_company_keywords(self):
        jd = """
        Company: Acme AI
        Role: Python Backend Engineer
        We need Python, SQL, Docker, REST API, and AWS experience.
        """
        result = analyze_jd(jd)
        self.assertEqual(result["company"], "Acme AI")
        self.assertIn("python", result["keywords"])
        self.assertIn("sql", result["keywords"])

    def test_pack_preserves_original_resume(self):
        profile = {
            "name": "Abhay",
            "email": "abhay@example.com",
            "resume": "EXPERIENCE\nBuilt inventory dashboards for operations teams.",
        }
        pack = generate_application_pack(profile, "Company: Contoso\nRole: Data Analyst\nSQL and Power BI")
        self.assertIn(profile["resume"], pack["resume"])
        self.assertIn("Referral request", pack["referralEmail"])


if __name__ == "__main__":
    unittest.main()

