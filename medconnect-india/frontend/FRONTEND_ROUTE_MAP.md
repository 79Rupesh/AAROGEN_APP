# Frontend route map

| Area | Route | Access |
| --- | --- | --- |
| Public website | `/`, `/about`, `/services`, `/contact`, `/faq`, `/privacy`, `/terms` | Public |
| Auth | `/login`, `/register` | Public |
| Health ID recovery | `/patient/recover` | Public recovery workflow |
| Patient records | `/patient` | Authenticated patient identity |
| Doctor | `/dashboard/doctor` | Authenticated doctor workflow |
| Laboratory workbench | `/lab` | Active laboratory membership |
| Lab roles | `/dashboard/{lab-admin,receptionist,technician,pathologist}` | Matching active membership |
| Partner portals | `/dashboard/{supplier,printing-partner}` | Authenticated; backend pending |
| Platform administration | `/platform` | `PLATFORM_ADMIN` |

Existing URLs are retained. No hospital routes are implemented.
