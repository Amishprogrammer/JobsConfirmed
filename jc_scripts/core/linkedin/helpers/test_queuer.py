import pytz
from datetime import datetime
from bson import ObjectId
from jc_scripts.core.linkedin.helpers.queue_helpers import publish_to_queue
from jc_scripts.core.db import get_jc_collection, upsert
from jc_scripts.core.logger import log

companies_coll = get_jc_collection('jobsconfirmed', 'companies')


companies_to_insert = [
  {
    "company_name": "Microsoft",
    "company_link": "https://www.linkedin.com/company/microsoft/"
  },
  {
    "company_name": "Google / Alphabet",
    "company_link": "https://www.linkedin.com/company/google/"
  },
  {
    "company_name": "Amazon",
    "company_link": "https://www.linkedin.com/company/amazon/"
  },
  {
    "company_name": "Apple",
    "company_link": "https://www.linkedin.com/company/apple/"
  },
  {
    "company_name": "IBM",
    "company_link": "https://www.linkedin.com/company/ibm/"
  },
  {
    "company_name": "Oracle",
    "company_link": "https://www.linkedin.com/company/oracle/"
  },
  {
    "company_name": "Salesforce",
    "company_link": "https://www.linkedin.com/company/salesforce/"
  },
  {
    "company_name": "Adobe",
    "company_link": "https://www.linkedin.com/company/adobe/"
  },
  {
    "company_name": "SAP",
    "company_link": "https://www.linkedin.com/company/sap/"
  },
  {
    "company_name": "VMware",
    "company_link": "https://www.linkedin.com/company/vmware/"
  },
  {
    "company_name": "Cisco",
    "company_link": "https://www.linkedin.com/company/cisco/"
  },
  {
    "company_name": "Intuit",
    "company_link": "https://www.linkedin.com/company/intuit/"
  },
  {
    "company_name": "ServiceNow",
    "company_link": "https://www.linkedin.com/company/servicenow/"
  },
  {
    "company_name": "Workday",
    "company_link": "https://www.linkedin.com/company/workday/"
  },
  {
    "company_name": "Atlassian",
    "company_link": "https://www.linkedin.com/company/atlassian/"
  },
  {
    "company_name": "Twilio",
    "company_link": "https://www.linkedin.com/company/twilio/"
  },
  {
    "company_name": "MongoDB",
    "company_link": "https://www.linkedin.com/company/mongodb/"
  },
  {
    "company_name": "Okta",
    "company_link": "https://www.linkedin.com/company/okta/"
  },
  {
    "company_name": "EPAM Systems",
    "company_link": "https://www.linkedin.com/company/epam-systems/"
  },
  {
    "company_name": "DocuSign",
    "company_link": "https://www.linkedin.com/company/docusign/"
  },
  {
    "company_name": "Amdocs",
    "company_link": "https://www.linkedin.com/company/amdocs/"
  },
  {
    "company_name": "Unity Technologies",
    "company_link": "https://www.linkedin.com/company/unity/"
  },
  {
    "company_name": "Datadog",
    "company_link": "https://www.linkedin.com/company/datadog/"
  },
  {
    "company_name": "Accenture",
    "company_link": "https://www.linkedin.com/company/accenture/"
  },
  {
    "company_name": "Tata Consultancy Services (TCS)",
    "company_link": "https://www.linkedin.com/company/tata-consultancy-services/"
  },
  {
    "company_name": "Infosys",
    "company_link": "https://www.linkedin.com/company/infosys"
  },
  {
    "company_name": "Wipro",
    "company_link": "https://www.linkedin.com/company/wipro"
  },
  {
    "company_name": "HCL Technologies",
    "company_link": "https://www.linkedin.com/company/hcl-technologies/"
  },
  {
    "company_name": "Tech Mahindra",
    "company_link": "https://www.linkedin.com/company/tech-mahindra/"
  },
  {
    "company_name": "Cognizant",
    "company_link": "https://www.linkedin.com/company/cognizant/"
  },
  {
    "company_name": "Capgemini",
    "company_link": "https://www.linkedin.com/company/capgemini/"
  },
  {
    "company_name": "LTI (L&T Infotech)",
    "company_link": "https://www.linkedin.com/company/lti/"
  },
  {
    "company_name": "Mphasis",
    "company_link": "https://www.linkedin.com/company/mphasis/"
  },
  {
    "company_name": "Mindtree",
    "company_link": "https://www.linkedin.com/company/mindtree/"
  },
  {
    "company_name": "Persistent Systems",
    "company_link": "https://www.linkedin.com/company/persistent-systems/"
  },
  {
    "company_name": "Zensar Technologies",
    "company_link": "https://www.linkedin.com/company/zensar/"
  },
  {
    "company_name": "Birlasoft",
    "company_link": "https://www.linkedin.com/company/birlasoft/"
  },
  {
    "company_name": "Icreativez Technologies",
    "company_link": "https://www.linkedin.com/company/icreativez-technologies/"
  },
  {
    "company_name": "ELEKS",
    "company_link": "https://www.linkedin.com/company/eleks/"
  },
  {
    "company_name": "Itransition",
    "company_link": "https://www.linkedin.com/company/itransition/"
  },
  {
    "company_name": "OpenXcell",
    "company_link": "https://www.linkedin.com/company/openxcell/"
  },
  {
    "company_name": "10Clouds",
    "company_link": "https://www.linkedin.com/company/10clouds/"
  }]

# 1️⃣ Insert or update companies in DB
for company in companies_to_insert:
    now = datetime.now(pytz.timezone('Asia/Kolkata'))
    doc = {
        "company_name": company["company_name"],
        "company_link": company["company_link"],
        "source": "linkedin",
        "createdAt": now,
        "updatedAt": now,
    }
    result = upsert(
        companies_coll,
        {"company_link": company["company_link"]},
        doc
    )
    log.info(f"Upserted company: {company['company_name']} -> {result}")

companies = companies_coll.find(
    {
        "_id": {"$gt": ObjectId("68da3dd95eee9c253c6661df")},
        "company_link": {"$exists": True}
    },
    {"_id": 1, "company_name": 1, "company_link": 1}
)

for company in companies:
    message = {
        "_id": str(company["_id"]),
        "url": company["company_link"]
    }
    publish_to_queue("companies_queue", message)
    log.info(f"Queued: {message}")
