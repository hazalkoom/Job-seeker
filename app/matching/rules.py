"""Declarative job preferences; no application or candidate identity data."""

import re


SKILLS: dict[str, list[str]] = {
    "Node.js / Express": [r"\bnode(?:\.js|js)\b", r"\bexpress(?:\.js)?\b"],
    "NestJS": [r"\bnest(?:\.js|js)\b"],
    "Django": [r"\bdjango\b"],
    "FastAPI": [r"\bfastapi\b"],
    "Python": [r"\bpython\b"],
    "Angular": [r"\bangular\b"],
    "React": [r"\breact(?:\.js|js)?\b"],
    "Next.js": [r"\bnext(?:\.js|js)\b"],
    "Frontend / Web": [r"\bhtml5?\b", r"\bcss3?\b", r"\btailwind\b"],
    "Docker / Containers & Linux": [
        r"\bdocker\b",
        r"\blinux\b",
        r"\bubuntu\b",
        r"\bbash\b",
        r"\bcontainers?\b",
        r"\bkubernetes\b",
        r"\bk3s\b",
    ],
    "TypeScript / JavaScript": [
        r"\btypescript\b",
        r"\bjavascript\b",
        r"\bnodejs\b",
    ],
    "SQL / Databases": [
        r"\bsql\b",
        r"\bpostgres(?:ql)?\b",
        r"\bmongodb\b",
        r"\bmysql\b",
        r"\bredis\b",
    ],
    "QA / Testing": [
        r"\bqa\b",
        r"\bquality\s+assurance\b",
        r"\btest\s+cases?\b",
        r"\btest\s+automation\b",
        r"\bmanual\s+testing\b",
        r"\bautomated\s+testing\b",
        r"\bregression\s+testing\b",
        r"\bapi\s+testing\b",
        r"\bselenium\b",
        r"\bplaywright\b",
        r"\bcypress\b",
        r"\bjest\b",
        r"\bpytest\b",
    ],
    "Application & IT Support": [
        r"\bapplication\s+support\b",
        r"\btechnical\s+support\b",
        r"\bit\s+support\b",
        r"\bcustomer\s+support\b",
        r"\bhelp\s*desk\b",
        r"\bservice\s*desk\b",
        r"\btroubleshooting\b",
        r"\bincident\s+management\b",
        r"\bticketing\b",
        r"\blinux\b",
        r"\bactive\s+directory\b",
    ],
}

AI_APPLICATION_SKILLS: dict[str, list[str]] = {
    "AI / LLM applications": [
        r"\bllms?\b",
        r"\blarge language models?\b",
        r"\bgenerative ai\b",
        r"\bgenai\b",
        r"\bai agents?\b",
        r"\bagentic(?: ai)?\b",
        r"\brag\b",
        r"\bretrieval[- ]augmented generation\b",
        r"\blangchain\b",
        r"\bllamaindex\b",
        r"\bopenai api\b",
        r"\banthropic api\b",
        r"\bmodel context protocol\b",
        r"\bmcp servers?\b",
        r"\bprompt engineering\b",
        r"\bopenai\b",
        r"\banthropic\b",
        r"\bclaude\b",
        r"\bvector (?:db|database|store)s?\b",
        r"\bembeddings?\b",
    ],
    # Workflow-automation / integration work is software development for this candidate.
    "Workflow automation / integrations": [
        r"\bn8n\b",
        r"\bzapier\b",
        r"\bmake\.com\b",
        r"\bintegromat\b",
        r"\bpower automate\b",
        r"\bworkflow automation\b",
        r"\bautomation workflows?\b",
        r"\bai workflows?\b",
        r"\bworkflow engine\b",
        r"\bapi integrations?\b",
        r"\bthird[- ]party integrations?\b",
        r"\bwebhooks?\b",
        r"\betl\b",
        r"\bautomation scripts?\b",
        r"\bbusiness process automation\b",
    ],
}

AI_CODING_TOOLS: dict[str, list[str]] = {
    "Claude Code": [r"\bclaude\s*code\b"],
    "OpenCode": [r"\bopencode\b"],
    "Antigravity": [r"\bantigravity(?:\s+cli)?\b"],
    "OpenAI Codex": [r"\b(?:openai\s+)?codex\b"],
    "GitHub Copilot": [r"\bgithub\s+copilot\b", r"\bcopilot\b"],
    "Cursor": [r"\bcursor\b"],
    "Windsurf": [r"\bwindsurf\b"],
    "Gemini CLI": [r"\bgemini\s+cli\b"],
    "AI-assisted / vibe coding": [
        r"\bai[- ]assisted (?:software )?(?:coding|development)\b",
        r"\bvibe[- ]?coding\b",
        r"\bai coding agents?\b",
    ],
}

IRRELEVANT_TITLE = [
    r"\bproduct\s+engineer\b",
    r"\bproduct\s+manager\b",
    r"\bproduct\s+owner\b",
    r"\bdata\s+analyst\b",
    r"\bbusiness\s+analyst\b",
    r"\bdata\s+scientist\b",
    r"\bapplied\s+scientist\b",
    r"\bresearch\s+scientist\b",
    r"\baccount\s+executive\b",
    r"\bsales\b",
    r"\brecruit(?:er|ing|ment)\b",
    r"\btalent\s+acquisition\b",
    r"\baccounting\b",
    r"\bcompensation\b",
    r"\bdevops\s+engineer\b",
    r"\bsecurity\s+engineer\b",
    r"\bnetwork(?:ing)?\s+engineer\b",
    r"\bembedded\b",
    r"\bmobile\s+(?:developer|engineer)\b",
    r"\breact\s*native\b",
    r"\bcall\s*center\b",
    r"\bcustomer\s+service\b",
    r"\bsre\b",
    r"\bsite\s+reliability\b",
    r"\bplatform\s+engineer\b",
    r"\bcloud\s+(?:architect|engineer|infrastructure)\b",
    r"\binfrastructure\s+engineer\b",
    r"\bdata\s+engineer\b",
    r"\bmlops\b",
    r"\bmachine\s+learning\s+(?:engineer|researcher|scientist)\b",
    r"\bai\s+research(?:er|scientist)?\b",
    r"\bdeep\s+learning\b",
    r"\bcomputer\s+vision\b",
    r"\bnlp\s+(?:engineer|researcher|scientist)\b",
]

SENIOR_TITLE = [
    r"\bsr\.?\b",
    r"\bsenior\b",
    r"\bstaff\b",
    r"\bprincipal\b",
    r"\blead\b",
    r"\bteam\s+lead\b",
    r"\btech(?:nical)?\s+lead\b",
    r"\bhead\s+of\b",
    r"\bmanager\b",
    r"\bdirector\b",
    r"\barchitect\b",
    r"\bfounding\s+engineer\b",
    r"\b(?:engineer|developer)\s*(?:iii|iv|3|4)\b",
]

MID_LEVEL_TITLE = [
    r"\bmid[- ]level\b",
    r"\bintermediate\b",
    r"\bengineer\s*(?:ii|2)\b",
    r"\bdeveloper\s*(?:ii|2)\b",
]

AI_TARGET_ROLE = [
    r"\b(?:ai|llm|generative ai|genai|agentic ai|ai automation|ai agent|llm application)\s+(?:application\s+)?(?:software\s+)?(?:engineer|developer)\b",
    r"\b(?:ai|llm)\s+application\s+(?:engineer|developer)\b",
    r"\b(?:workflow|automation)\s+(?:software\s+)?(?:engineer|developer)\b",
    r"\b(?:ai|llm|genai|gen\s*ai|generative\s+ai|agentic)\b.{0,40}\b(?:workflows?|automations?|integrations?|agents?)\b.{0,25}\b(?:engineer|developer)\b",
    r"\b(?:ai|llm)\s+(?:workflow|automation|integration)s?\s+(?:specialist|builder)\b",
    r"\b(?:workflow|process|business|intelligent)\s+automation\s+(?:engineer|developer|specialist)\b",
    r"\bautomation\s+(?:engineer|developer)\b",
    r"\bintegrations?\s+(?:software\s+)?(?:engineer|developer)\b",
    r"\bvibe[- ]?coding\s+(?:engineer|developer)\b",
    r"\bvibe[- ]?coder\b",
    r"\bagentic\s+(?:software\s+)?(?:engineer|developer)\b",
    r"\bai[- ]assisted\s+(?:software\s+)?(?:engineer|developer)\b",
]

QA_TARGET_ROLE = [
    r"\bqa\s*(?:engineer|developer|tester|analyst|specialist|testing)?\b",
    r"\bquality\s+assurance\s*(?:engineer|developer|tester|analyst|specialist|testing)?\b",
    r"\b(?:software\s+|manual\s+|automation\s+|junior\s+)?test(?:er|ing)\b",
    r"\b(?:software\s+)?test\s+(?:engineer|developer|automation|analyst|specialist)\b",
    r"\bqa\s+automation\s*(?:engineer|developer)?\b",
    r"\bautomation\s+test(?:er|ing|engineer)?\b",
    r"\bsdet\b",
    r"\bquality\s+(?:engineer|analyst)\b",
]

SUPPORT_TARGET_ROLE = [
    r"\bapplication\s+support\s*(?:engineer|specialist|analyst|developer|technician)?\b",
    r"\btechnical\s+support\s*(?:engineer|specialist|analyst|technician|representative|associate)?\b",
    r"\bsupport\s+(?:engineer|specialist|developer|analyst|technician)\b",
    r"\bcustomer\s+support\s+engineer\b",
    r"\bdeveloper\s+support\s*(?:engineer|specialist)?\b",
    r"\bit\s+(?:support|specialist|technician|administrator|engineer|analyst|help\s*desk)\b",
    r"\b(?:help\s*desk|service\s*desk|desktop\s+support|systems?\s+support|production\s+support|cloud\s+support|platform\s+support)\b",
    r"\bsolutions?\s+engineer\b",
    r"\bcustomer\s+solutions?\s*(?:engineer|specialist)?\b",
    r"\bimplementation\s+(?:engineer|specialist)\b",
]

TARGET_ROLE = [
    r"\bbackend\b",
    r"\bback[- ]end\b",
    r"\bfull[- ]?stack\b",
    r"\bfrontend\b",
    r"\bfront[- ]end\b",
    r"\bsoftware\s+(?:engineer|developer|development)\b",
    r"\bweb\s+(?:developer|engineer|development)\b",
    r"\bapplication\s+(?:developer|engineer)\b",
    r"\b(?:junior|entry[- ]level|graduate|associate|trainee|intern(?:ship)?)\s+(?:developer|engineer|programmer)\b",
    r"\b(?:python|django|fastapi|node(?:\.js|js)?|nestjs|express|angular|react|next(?:\.js|js)?|vue|typescript|javascript)\s+(?:engineer|developer|programmer|backend|back[- ]end|frontend|front[- ]end|full[- ]?stack)\b",
]

EXCLUDED_TITLE = [
    r"\bjava\b",
    r"\bspring(?:\s*boot)?\b",
    r"\bphp\b",
    r"\blaravel\b",
    r"\bsymfony\b",
    r"\bgolang\b",
    r"\bgo\s+(?:developer|engineer|backend)\b",
    r"(?:^|[\s(])\.net\b",
    r"\bc#(?:\s|$|\))",
    r"\basp\.net\b",
    r"\bruby\b",
    r"\bon\s+rails\b",
    r"\bc\+\+(?=\s|$|\))",
    r"\b(?:rust|elixir|scala|kotlin|swift|objective-c|flutter|android|ios)\b",
]

NON_ENGLISH_TITLE = [
    r"\b(?:french|german|spanish|italian|dutch|portuguese|polish|russian|turkish|hebrew|japanese|korean|mandarin|chinese)[- ]speaking\b",
    r"\bentwickler(?:in)?\b",
    r"\b(?:fluent|native)\s+(?:in\s+)?(?:french|german|spanish|italian|dutch|portuguese|polish|russian|turkish|hebrew|japanese|korean|mandarin)\b",
]

NON_ENGLISH_BODY = [
    r"\b(?:fluent|fluency|native|c1|c2|b2)\s+(?:level\s+)?(?:in\s+)?(?:french|german|spanish|italian|dutch|portuguese|polish|russian|turkish|hebrew|japanese|korean|mandarin)\s+(?:language\s+)?(?:is\s+)?(?:required|mandatory|must|essential)\b",
    r"\b(?:must|need to|required to)\s+(?:be\s+)?(?:fluent|native|proficient)?\s*(?:in|speak|write)\s+(?:fluent\s+)?(?:french|german|spanish|italian|dutch|portuguese|polish|russian|turkish|hebrew|japanese|korean|mandarin)\b",
]


ENTRY = [
    r"\bintern(ship)?\b",
    r"\bjunior\b",
    r"\bgraduate\b",
    r"\bentry[- ]level\b",
    r"\bfresher\b",
    r"\bnew grad(?:uate)?\b",
    r"\bno experience\b",
    r"\bwithout experience\b",
    r"\b0\s*[-–to]+\s*1\s*years?\b",
    r"\b1\s*[-–to]+\s*year\b",
    r"\b1\+?\s*years?\b",
    r"\bup to one year\b",
    r"\bearly career\b",
    r"\btrainee\b",
]

LOCAL_CITIES = [
    "cairo",
    "mansoura",
    "giza",
    "smart village",
    "new cairo",
    "nasr city",
    "nasser city",
    "maadi",
    "heliopolis",
    "sheikh zayed",
    "6th of october",
    "october city",
    "10th of ramadan",
    "obour",
    "dokki",
    "mohandessin",
    "zamalek",
    "tagamoa",
    "fifth settlement",
    "5th settlement",
    "rehab",
    "madinaty",
    "shorouk",
]

NON_LOCAL_EGYPT_CITIES = (
    "alexandria",
    "aswan",
    "luxor",
    "hurghada",
    "sharm",
    "assiut",
    "port said",
    "suez",
    "ismailia",
    "tanta",
    "damanhur",
    "zagazig",
    "minya",
    "sohag",
    "qena",
    "beni suef",
    "fayoum",
    "kafr el sheikh",
    "damietta",
    "ameria",
    "amreya",
    "bolkly",
)

REMOTE_WORDS = [
    r"\bremote\b",
    r"\bwork from home\b",
    r"\bdistributed\b",
    r"\btelecommute\b",
]


WORLDWIDE_ELIGIBILITY = [
    r"\bremote\s*(?:[-–,:]\s*|\s+)(?:worldwide|anywhere|globally)\b",
    r"\bworldwide remote\b",
    r"\bremote\s+(?:position|role|job)\b.{0,60}\b(?:available|open|eligible|accepting)\b.{0,40}\b(?:worldwide|anywhere|all countries|any country)\b",
    r"\bwork(?:ing)? remotely from anywhere(?: in the world)?\b",
    r"\bwork from anywhere(?: in the world)?\b",
    r"\b(?:hire|hiring|recruiting)\s+(?:remote\s+)?(?:employees|applicants|candidates|workers)?\s*worldwide\b",
    r"\b(?:applicants|candidates|employees|workers)\b.{0,60}\b(?:may be based|can be based|can work|may work|accepted|eligible)\b.{0,40}\b(?:anywhere|worldwide|in any country)\b",
    r"\bopen to applicants worldwide\b",
    r"\b(?:all countries|any country)\b.{0,50}\b(?:remote|work|hire|applicants|candidates|employees)\b",
]

WORLDWIDE_APPLICANT_ELIGIBILITY = [
    r"\bremote\s+(?:position|role|job)\b.{0,60}\b(?:available|open|eligible|accepting)\b.{0,40}\b"
    r"(?:worldwide|anywhere|all countries|any country)\b",
    r"\b(?:hire|hiring|recruiting)\s+(?:remote\s+)?(?:employees|applicants|candidates|workers)?\s*worldwide\b",
    r"\b(?:applicants|candidates|employees|workers)\b.{0,60}\b(?:may be based|can be based|can work|may work|accepted|eligible)\b"
    r".{0,40}\b(?:anywhere|worldwide|in any country)\b",
    r"\bopen to applicants worldwide\b",
    r"\b(?:all countries|any country)\b.{0,50}\b(?:remote|work|hire|applicants|candidates|employees)\b",
]

WORLDWIDE_LOCATION_LABELS = [
    r"^\s*(?:(?:remote|home\s*based)\s*[-–,:]?\s*)?(?:worldwide|anywhere|global(?:ly)?)"
    r"(?:\s*\([^)]*\))?\s*$",
    r"^\s*(?:worldwide|global)\s+remote\s*$",
    r"^\s*work from anywhere(?: in the world)?\s*$",
]

EGYPT_ELIGIBILITY = [
    r"\begyptian applicants\b",
    r"\bapplicants? (?:based in|located in|from) egypt\b",
    r"\bcandidates? (?:based in|located in|from) egypt\b",
    r"\bopen to (?:applicants?|candidates?) from egypt\b",
    r"\b(?:remote|work(?:ing)? remotely) (?:from|in) egypt\b",
    r"\bwork from egypt\b",
    r"\begypt[- ]based (?:remote|candidates|applicants|employees)\b",
    r"\b(?:hiring|hire|recruiting) (?:in|from) egypt\b",
    r"\bavailable to (?:applicants?|candidates?|employees) based in egypt\b",
]

REGIONAL_ELIGIBILITY = [
    r"\bemea\b",
    r"\bmena\b",
    r"(?<!south )\bafrica\b",
    r"\bnorth africa\b",
    r"\bmiddle east\b",
]

_EGYPT_INCLUSIVE_REGION = r"(?:emea|mena|(?:north )?africa|(?:the )?middle east)\b"
REGIONAL_LOCATION_LABELS = [
    rf"^\s*(?:remote[\s:;,-]+)?{_EGYPT_INCLUSIVE_REGION}(?:[\s:;,-]+remote)?\s*$",
]
REGIONAL_APPLICANT_ELIGIBILITY = [
    rf"\b(?:hiring|hire|recruiting)\s+(?:in|from|across|within)\s+{_EGYPT_INCLUSIVE_REGION}",
    rf"\b(?:open|available)\s+to\s+(?:applicants?|candidates?|employees)\s+(?:in|from|across|within)\s+{_EGYPT_INCLUSIVE_REGION}",
    rf"\b(?:applicants?|candidates?|employees)\s+(?:(?:must|may)\s+be\s+)?(?:(?:based|located|residing)\s+)?(?:in|from|across|within)\s+{_EGYPT_INCLUSIVE_REGION}",
    rf"\b(?:work(?:ing)? remotely|remote work)\s+(?:from|in|within)\s+{_EGYPT_INCLUSIVE_REGION}",
]

_COUNTRY_OR_REGION = (
    r"(?:the\s+)?(?:United States|U\.?S\.?A?\.?|USA|Canada|United Kingdom|UK|"
    r"Ireland|Germany|Portugal|Serbia|North Macedonia|Macedonia|France|Spain|Italy|"
    r"Netherlands|Poland|Greece|Belgium|Austria|Switzerland|Denmark|Sweden|Norway|"
    r"Finland|Iceland|Czechia|Czech Republic|Romania|Bulgaria|Croatia|Slovenia|"
    r"Slovakia|Hungary|Estonia|Latvia|Lithuania|Cyprus|Luxembourg|Malta|"
    r"European Union|EU|EEA|Europe|Australia|New Zealand|India|Singapore|"
    r"Philippines|Brazil|Mexico|Argentina|Chile|Colombia|Peru|Costa Rica|"
    r"Latin America|LATAM|Asia-Pacific|Asia Pacific|APAC|North America|"
    r"South Africa|Nigeria|Kenya|Turkey|Turkiye|UAE|United Arab Emirates|"
    r"Saudi Arabia|Israel|Pakistan|Ukraine|Japan|China|Hong Kong|Malaysia|"
    r"Indonesia|Vietnam|Thailand|Uruguay|Ecuador|Dominican Republic)"
)

_CANDIDATE_LOCATION_RESTRICTIONS = [
    re.compile(
        rf"\b(?:must|required to|need to|have to)\s+(?:be\s+)?"
        rf"(?:based|located|resident|living|residing)\s+(?:in|within)\s+"
        rf"{_COUNTRY_OR_REGION}\b",
        re.I,
    ),
    re.compile(
        rf"\b(?:must|required to|need to|have to)\s+(?:live|reside)\s+"
        rf"(?:in|within)\s+{_COUNTRY_OR_REGION}\b",
        re.I,
    ),
    re.compile(
        rf"\b(?:only\s+)?(?:open|available|restricted|limited)\s+to\s+"
        rf"(?:applicants|candidates|residents|employees|contractors)\s+"
        rf"(?:who are\s+)?(?:based|located|resident|living|residing)\s+"
        rf"(?:in|within)\s+{_COUNTRY_OR_REGION}\b",
        re.I,
    ),
    re.compile(
        rf"\b(?:must|required to|need to|have to)\s+(?:have|possess)\s+"
        rf"(?:the\s+)?(?:right|legal right|authorization|authorisation|"
        rf"work authorization|work authorisation)\s+to work in\s+"
        rf"{_COUNTRY_OR_REGION}\b",
        re.I,
    ),
    re.compile(
        rf"\b(?:remote|work)\s+(?:only\s+)?(?:within|from)\s+"
        rf"{_COUNTRY_OR_REGION}\b",
        re.I,
    ),
]

RESTRICTED_COUNTRY_TERMS = [rf"\b{_COUNTRY_OR_REGION}\b"]

US_WORK_RESTRICTIONS = [
    (
        r"\b(?:must|required|requires|requiring|need(?:s)?)\b.{0,80}"
        r"\b(?:be\s+)?(?:legally\s+)?(?:authorized|authorised|eligible|permitted)\s+to work\b"
        r".{0,50}\b(?:the\s+)?(?:united states(?: of america)?|u\.?s\.?a?\.?|usa)\b"
    ),
    (
        r"\b(?:u\.?s\.?a?\.?|usa|united states(?: of america)?)\s+"
        r"(?:work authorization|work permit|working rights)\b"
        r".{0,50}\b(?:required|mandatory|must have|essential)\b"
    ),
    (
        r"\b(?:must|required|requires|requiring|need(?:s)?)\b.{0,80}"
        r"\b(?:work authorization|work permit|working rights|permission to work)\b"
        r".{0,50}\b(?:in|for)\s+(?:the\s+)?"
        r"(?:united states(?: of america)?|u\.?s\.?a?\.?|usa)\b"
    ),
    (
        r"\b(?:must|required|requires|requiring|only applicants?|only candidates?)\b"
        r".{0,80}\b(?:be\s+)?(?:located|based|reside|live)\s+in\s+"
        r"(?:the\s+)?(?:united states(?: of america)?|u\.?s\.?a?\.?|usa)\b"
    ),
    (
        r"\b(?:must|required|requires|requiring|only applicants?|only candidates?)\b"
        r".{0,50}\b(?:be\s+)?in\s+(?:the\s+)?"
        r"(?:united states(?: of america)?|u\.?s\.?a?\.?|usa)\b"
    ),
    (
        r"\b(?:must|required|requires|only)\b.{0,60}"
        r"\b(?:u\.?s\.?a?\.?|usa|united states)\s+"
        r"(?:citizen|citizens|citizenship|permanent resident|green card holder)\b"
    ),
    (
        r"\b(?:u\.?s\.?a?\.?|usa|united states)\s+"
        r"(?:citizens|permanent residents|green card holders)\s+only\b"
    ),
    (
        r"\b(?:united states|u\.?s\.?a?\.?|usa)\b.{0,100}"
        r"\b(?:visa sponsorship|work visa sponsorship)\b.{0,60}"
        r"\b(?:not available|not provided|will not sponsor|cannot sponsor|does not sponsor)\b"
    ),
    (
        r"\b(?:visa sponsorship|work visa sponsorship)\b.{0,60}"
        r"\b(?:not available|not provided|will not sponsor|cannot sponsor|does not sponsor)\b"
        r".{0,100}\b(?:united states|u\.?s\.?a?\.?|usa)\b"
    ),
]


_TZ_RANGE = re.compile(
    r"(?:utc|gmt)\s*([+-]?\s*\d{1,2})(?::\d{2})?\s*(?:to|-|–|and|through)\s*(?:utc|gmt)?\s*([+-]?\s*\d{1,2})(?::\d{2})?",
    re.I,
)
