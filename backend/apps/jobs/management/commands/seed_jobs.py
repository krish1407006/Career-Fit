"""Seed 25 realistic India-market job listings from well-known companies.

Usage:
    python manage.py seed_jobs [--hide-demo]

Idempotent: jobs are keyed by ``(recruiter, company_name, title)`` so re-running
only adds missing roles and never duplicates or overwrites existing rows.

``--hide-demo`` deactivates the generic "Acme Tech Solutions" demo jobs so the
student job board shows only the real listings (rows are hidden, not deleted, so
any existing applications are preserved).
"""

from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.accounts.models import RecruiterProfile
from apps.jobs.models import Job

DEMO_RECRUITER_PASSWORD = "Recruiter@123"

# Skill catalog entries that the demo seeder does not already create.
EXTRA_SKILLS = [
    ("Spring", "backend"), ("Ruby", "language"), ("Android", "mobile"),
    ("Airflow", "data"), ("React Native", "mobile"), ("Kafka", "backend"),
]

# 25 real companies hiring in India. Salary ranges are indicative LPA figures.
JOBS = [
    {
        "company_name": "Tata Consultancy Services", "title": "Software Engineer (Backend)",
        "description": "Build and maintain backend services for large enterprise clients, working with Python and relational databases.",
        "responsibilities": ["Develop REST APIs in Python", "Write and review SQL schema changes", "Collaborate with client delivery teams"],
        "skills_required": ["Python", "Django", "SQL", "REST API", "Git"],
        "preferred_skills": ["Docker", "PostgreSQL"],
        "job_type": "full_time", "location": "Pune", "salary_range": "3.6-7 LPA",
        "education_required": "B.E./B.Tech in CS/IT", "min_cgpa": 6.0,
        "experience_required": "0-2 years", "openings": 12, "deadline_days": 45,
    },
    {
        "company_name": "Infosys", "title": "Systems Engineer",
        "description": "Work on enterprise application development and maintenance across Java-based systems.",
        "responsibilities": ["Develop and test Java modules", "Fix production defects", "Participate in Agile ceremonies"],
        "skills_required": ["Java", "SQL", "Git", "Linux"],
        "preferred_skills": ["Spring", "REST API"],
        "job_type": "full_time", "location": "Bengaluru", "salary_range": "3.6-6.5 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 6.0,
        "experience_required": "0-2 years", "openings": 20, "deadline_days": 40,
    },
    {
        "company_name": "Wipro", "title": "Full Stack Developer",
        "description": "Design and deliver full-stack features across Java services and React interfaces.",
        "responsibilities": ["Build React screens", "Develop Java/Node.js services", "Write unit and integration tests"],
        "skills_required": ["Java", "React", "Node.js", "SQL", "JavaScript"],
        "preferred_skills": ["Docker", "AWS"],
        "job_type": "full_time", "location": "Hyderabad", "salary_range": "4-8 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 5.5,
        "experience_required": "1-3 years", "openings": 8, "deadline_days": 45,
    },
    {
        "company_name": "HCLTech", "title": "Software Engineer",
        "description": "Develop systems software and tooling with a focus on performance and reliability.",
        "responsibilities": ["Write C++ and Python components", "Debug on Linux", "Maintain automated tests"],
        "skills_required": ["C++", "Python", "Linux", "Git"],
        "preferred_skills": ["Docker", "Operating Systems"],
        "job_type": "full_time", "location": "Noida", "salary_range": "3.5-7 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 6.0,
        "experience_required": "0-2 years", "openings": 10, "deadline_days": 50,
    },
    {
        "company_name": "Tech Mahindra", "title": "Frontend Developer",
        "description": "Create responsive, accessible web interfaces for telecom and enterprise products.",
        "responsibilities": ["Build reusable React components", "Integrate REST APIs", "Ensure cross-browser compatibility"],
        "skills_required": ["React", "JavaScript", "HTML", "CSS"],
        "preferred_skills": ["TypeScript", "REST API"],
        "job_type": "full_time", "location": "Pune", "salary_range": "4-7 LPA",
        "education_required": "Any engineering degree", "min_cgpa": 5.5,
        "experience_required": "0-2 years", "openings": 6, "deadline_days": 40,
    },
    {
        "company_name": "Accenture India", "title": "Application Developer",
        "description": "Build and support cloud-hosted business applications for global clients.",
        "responsibilities": ["Develop Java/Spring services", "Deploy on AWS", "Work directly with client stakeholders"],
        "skills_required": ["Java", "Spring", "SQL", "AWS"],
        "preferred_skills": ["Docker", "Kubernetes"],
        "job_type": "full_time", "location": "Gurugram", "salary_range": "5-9 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 6.0,
        "experience_required": "1-3 years", "openings": 15, "deadline_days": 45,
    },
    {
        "company_name": "Capgemini India", "title": "Data Analyst",
        "description": "Turn raw business data into dashboards and insights for client decision-making.",
        "responsibilities": ["Write complex SQL queries", "Build Power BI dashboards", "Present findings to stakeholders"],
        "skills_required": ["SQL", "Python", "Power BI", "Pandas"],
        "preferred_skills": ["Tableau", "NumPy"],
        "job_type": "full_time", "location": "Mumbai", "salary_range": "5-8 LPA",
        "education_required": "Any degree with quantitative focus", "min_cgpa": 6.0,
        "experience_required": "0-2 years", "openings": 7, "deadline_days": 40,
    },
    {
        "company_name": "Cognizant", "title": "DevOps Engineer",
        "description": "Automate build, deployment and monitoring pipelines for cloud-native services.",
        "responsibilities": ["Maintain CI/CD pipelines", "Manage Kubernetes workloads", "Harden Linux and AWS infrastructure"],
        "skills_required": ["Docker", "Kubernetes", "AWS", "Linux", "Git"],
        "preferred_skills": ["Python", "Networking"],
        "job_type": "full_time", "location": "Chennai", "salary_range": "6-10 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 6.5,
        "experience_required": "1-3 years", "openings": 5, "deadline_days": 50,
    },
    {
        "company_name": "Amazon India", "title": "Software Development Engineer",
        "description": "Design and ship large-scale distributed systems serving millions of customers.",
        "responsibilities": ["Own end-to-end service design", "Write production-grade Java/Python", "Participate in on-call rotations"],
        "skills_required": ["Data Structures", "Algorithms", "Java", "System Design"],
        "preferred_skills": ["AWS", "Python"],
        "job_type": "full_time", "location": "Bengaluru", "salary_range": "20-35 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 7.0,
        "experience_required": "0-3 years", "openings": 10, "deadline_days": 35,
    },
    {
        "company_name": "Microsoft India", "title": "Software Engineer II",
        "description": "Build reliable cloud platform features used by enterprises worldwide.",
        "responsibilities": ["Develop services in C++/Python", "Design scalable APIs", "Mentor junior engineers"],
        "skills_required": ["C++", "Python", "System Design", "Azure"],
        "preferred_skills": ["Data Structures", "Algorithms"],
        "job_type": "full_time", "location": "Hyderabad", "salary_range": "25-40 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 7.5,
        "experience_required": "2-5 years", "openings": 6, "deadline_days": 35,
    },
    {
        "company_name": "Google India", "title": "Software Engineer",
        "description": "Work on products at global scale with a strong emphasis on algorithms and system design.",
        "responsibilities": ["Design and implement core features", "Write high-quality tested code", "Drive technical design reviews"],
        "skills_required": ["Data Structures", "Algorithms", "System Design", "Go"],
        "preferred_skills": ["C++", "Python"],
        "job_type": "full_time", "location": "Bengaluru", "salary_range": "30-45 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 8.0,
        "experience_required": "1-4 years", "openings": 8, "deadline_days": 30,
    },
    {
        "company_name": "Flipkart", "title": "Backend Engineer",
        "description": "Build high-throughput backend services for e-commerce at festival-sale scale.",
        "responsibilities": ["Develop Java/Python microservices", "Optimize caching with Redis", "Model MySQL schemas"],
        "skills_required": ["Java", "Python", "Redis", "MySQL", "System Design"],
        "preferred_skills": ["Kafka", "Docker"],
        "job_type": "full_time", "location": "Bengaluru", "salary_range": "15-25 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 7.0,
        "experience_required": "1-4 years", "openings": 6, "deadline_days": 35,
    },
    {
        "company_name": "Swiggy", "title": "Frontend Engineer",
        "description": "Craft fast, delightful web experiences for food delivery customers and partners.",
        "responsibilities": ["Build React/TypeScript features", "Query GraphQL APIs", "Improve web performance"],
        "skills_required": ["React", "TypeScript", "JavaScript", "GraphQL"],
        "preferred_skills": ["HTML", "CSS"],
        "job_type": "full_time", "location": "Bengaluru", "salary_range": "12-20 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 6.5,
        "experience_required": "1-3 years", "openings": 4, "deadline_days": 40,
    },
    {
        "company_name": "Zomato", "title": "Data Engineer",
        "description": "Build data pipelines that power analytics and personalisation for millions of orders.",
        "responsibilities": ["Author Airflow DAGs", "Build Spark/Python pipelines", "Model warehouse tables in SQL"],
        "skills_required": ["Python", "SQL", "Pandas", "AWS", "Airflow"],
        "preferred_skills": ["PostgreSQL", "Kafka"],
        "job_type": "full_time", "location": "Gurugram", "salary_range": "12-20 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 6.5,
        "experience_required": "1-4 years", "openings": 4, "deadline_days": 40,
    },
    {
        "company_name": "Razorpay", "title": "Backend Developer",
        "description": "Build payment APIs and services handling high-volume financial transactions.",
        "responsibilities": ["Develop Django/Python services", "Ensure idempotent payment flows", "Harden PostgreSQL and Redis usage"],
        "skills_required": ["Python", "Django", "PostgreSQL", "Redis", "REST API"],
        "preferred_skills": ["Docker", "AWS"],
        "job_type": "full_time", "location": "Bengaluru", "salary_range": "14-22 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 7.0,
        "experience_required": "1-3 years", "openings": 5, "deadline_days": 35,
    },
    {
        "company_name": "PhonePe", "title": "Android Developer",
        "description": "Build and optimize the Android app used for UPI payments by millions of users.",
        "responsibilities": ["Develop features in Kotlin", "Optimise app performance", "Integrate secure REST APIs"],
        "skills_required": ["Kotlin", "Java", "Android", "REST API"],
        "preferred_skills": ["React Native", "Git"],
        "job_type": "full_time", "location": "Bengaluru", "salary_range": "15-24 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 7.0,
        "experience_required": "1-4 years", "openings": 4, "deadline_days": 40,
    },
    {
        "company_name": "Paytm", "title": "Machine Learning Engineer",
        "description": "Build ML models for risk, fraud detection and personalisation in fintech.",
        "responsibilities": ["Train and evaluate models", "Deploy models to production", "Build feature pipelines with Pandas"],
        "skills_required": ["Machine Learning", "Python", "TensorFlow", "NLP"],
        "preferred_skills": ["PyTorch", "Pandas"],
        "job_type": "full_time", "location": "Noida", "salary_range": "15-25 LPA",
        "education_required": "M.Tech/M.Sc or B.Tech", "min_cgpa": 7.5,
        "experience_required": "1-3 years", "openings": 3, "deadline_days": 45,
    },
    {
        "company_name": "CRED", "title": "Software Engineer (Backend)",
        "description": "Design robust backend systems for a premium credit-card and rewards platform.",
        "responsibilities": ["Build Java/Python services", "Design scalable data models", "Write rigorous tests"],
        "skills_required": ["Java", "Python", "System Design", "Redis"],
        "preferred_skills": ["PostgreSQL", "Kafka"],
        "job_type": "full_time", "location": "Bengaluru", "salary_range": "18-30 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 7.5,
        "experience_required": "2-5 years", "openings": 4, "deadline_days": 35,
    },
    {
        "company_name": "Meesho", "title": "Full Stack Developer",
        "description": "Ship full-stack features for India's fast-growing social commerce platform.",
        "responsibilities": ["Build React frontends", "Develop Node.js/Python APIs", "Optimise SQL queries"],
        "skills_required": ["React", "Node.js", "Python", "SQL"],
        "preferred_skills": ["TypeScript", "Docker"],
        "job_type": "full_time", "location": "Bengaluru", "salary_range": "12-20 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 6.5,
        "experience_required": "1-3 years", "openings": 5, "deadline_days": 40,
    },
    {
        "company_name": "Zoho Corporation", "title": "Software Developer",
        "description": "Build business software products used by small and mid-size companies worldwide.",
        "responsibilities": ["Develop Java/JavaScript modules", "Write SQL-backed features", "Maintain automated tests"],
        "skills_required": ["Java", "JavaScript", "SQL", "Git"],
        "preferred_skills": ["React", "MySQL"],
        "job_type": "full_time", "location": "Chennai", "salary_range": "5.5-9 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 6.0,
        "experience_required": "0-2 years", "openings": 10, "deadline_days": 45,
    },
    {
        "company_name": "Freshworks", "title": "Product Engineer",
        "description": "Build customer-engagement SaaS features across the stack for global customers.",
        "responsibilities": ["Develop Ruby/JavaScript services", "Integrate REST APIs", "Collaborate with product and design"],
        "skills_required": ["Ruby", "JavaScript", "SQL", "REST API"],
        "preferred_skills": ["React", "Docker"],
        "job_type": "full_time", "location": "Chennai", "salary_range": "8-14 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 6.5,
        "experience_required": "1-3 years", "openings": 6, "deadline_days": 45,
    },
    {
        "company_name": "Zerodha", "title": "Backend Developer",
        "description": "Build low-latency trading and investing backends with a small, high-ownership team.",
        "responsibilities": ["Develop Python/Django services", "Optimise PostgreSQL queries", "Use Redis for caching and queues"],
        "skills_required": ["Python", "Django", "PostgreSQL", "Redis"],
        "preferred_skills": ["Linux", "Docker"],
        "job_type": "full_time", "location": "Bengaluru", "salary_range": "12-20 LPA",
        "education_required": "B.E./B.Tech", "min_cgpa": 6.5,
        "experience_required": "1-3 years", "openings": 3, "deadline_days": 50,
    },
    {
        "company_name": "Groww", "title": "Data Analyst",
        "description": "Analyse user and product data to guide growth and investing decisions.",
        "responsibilities": ["Write SQL for product metrics", "Automate reports in Python", "Build Tableau dashboards"],
        "skills_required": ["SQL", "Python", "Tableau", "Pandas"],
        "preferred_skills": ["Power BI", "NumPy"],
        "job_type": "full_time", "location": "Bengaluru", "salary_range": "8-14 LPA",
        "education_required": "Any degree with quantitative focus", "min_cgpa": 6.0,
        "experience_required": "0-2 years", "openings": 4, "deadline_days": 40,
    },
    {
        "company_name": "Google India", "title": "Software Engineering Intern",
        "description": "Work alongside Google engineers on a real product project for a 12-16 week internship.",
        "responsibilities": ["Implement a scoped project", "Write tested code", "Present results to the team"],
        "skills_required": ["Python", "Data Structures", "Algorithms", "Git"],
        "preferred_skills": ["C++", "Go"],
        "job_type": "internship", "location": "Bengaluru", "salary_range": "Stipend 80k/month",
        "education_required": "Pursuing B.E./B.Tech", "min_cgpa": None,
        "experience_required": "Fresher", "openings": 15, "deadline_days": 30,
    },
    {
        "company_name": "Microsoft India", "title": "Research Intern",
        "description": "Contribute to applied machine-learning research with the Microsoft Research India team.",
        "responsibilities": ["Experiment with ML models", "Analyse datasets", "Co-author internal research notes"],
        "skills_required": ["Machine Learning", "Python", "NLP", "TensorFlow"],
        "preferred_skills": ["PyTorch", "Pandas"],
        "job_type": "internship", "location": "Hyderabad", "salary_range": "Stipend 60k/month",
        "education_required": "Pursuing B.Tech/M.Tech", "min_cgpa": None,
        "experience_required": "Fresher", "openings": 10, "deadline_days": 30,
    },
]


def _skills(names):
    """Resolve skill names case-insensitively, creating missing catalog rows."""
    from apps.jobs.models import Skill

    result = []
    for name in names or []:
        name = str(name).strip()
        if not name:
            continue
        skill = Skill.objects.filter(name__iexact=name).first()
        if skill is None:
            skill = Skill.objects.create(name=name)
        result.append(skill)
    return result


class Command(BaseCommand):
    help = "Seed 25 realistic India-market job listings."

    def add_arguments(self, parser):
        parser.add_argument(
            "--hide-demo", action="store_true",
            help="Deactivate the generic 'Acme Tech Solutions' demo jobs.",
        )

    def handle(self, *args, **options):
        User = get_user_model()
        recruiter = User.objects.filter(username="acme_recruiter").first()
        if recruiter is None:
            recruiter = User.objects.create_user(
                username="acme_recruiter",
                email="recruiter@acmehr.local",
                first_name="Acme",
                last_name="Hiring",
                role=User.Role.RECRUITER,
            )
            recruiter.set_password(DEMO_RECRUITER_PASSWORD)
            recruiter.save()
        RecruiterProfile.objects.get_or_create(
            user=recruiter,
            defaults={"company_name": "Acme Tech Solutions", "location": "Bengaluru"},
        )

        from apps.jobs.models import Skill

        for name, category in EXTRA_SKILLS:
            Skill.objects.get_or_create(name=name, defaults={"category": category})

        created = 0
        for raw in JOBS:
            data = dict(raw)
            required = data.pop("skills_required", [])
            preferred = data.pop("preferred_skills", [])
            deadline_days = data.pop("deadline_days", 45)
            company = data.pop("company_name")
            title = data.pop("title")
            job, was_created = Job.objects.get_or_create(
                recruiter=recruiter,
                company_name=company,
                title=title,
                defaults={
                    **data,
                    "application_deadline": date.today() + timedelta(days=deadline_days),
                },
            )
            if was_created:
                job.required_skills.set(_skills(required))
                job.preferred_skills.set(_skills(preferred))
                created += 1

        if options["hide_demo"]:
            hidden = Job.objects.filter(
                company_name="Acme Tech Solutions", is_active=True,
            ).update(is_active=False)
            self.stdout.write(f"Deactivated {hidden} demo job(s).")

        total = Job.objects.filter(is_active=True).count()
        self.stdout.write(self.style.SUCCESS(
            f"Seeded {created} new job(s); {total} active jobs available."
        ))
