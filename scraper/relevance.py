"""Topic tagging, relevance and career-level classification.

Every job from every source goes through classify(). To tune what the site
shows, edit the patterns here -- sources don't carry their own keyword lists.
"""

import re

BIO = "Bioinformatics"
NGS = "NGS & sequencing"
AI = "AI & machine learning"
LLM = "LLM & agentic AI"

TOPICS = {
    BIO: re.compile(
        r"bio-?informati|computational (?:\w+ ){0,2}(?:biolog|genomic|genetic|biochem|protein|immunolog|oncolog|neurosci|postdoc)"
        r"|(?:biolog|genom|protein|omics)\w* data (?:scien|engineer|analy|curat|steward)|biostatistic|biomedical (?:informatic|data scien)"
        r"|(?:multi-?|prote|metabol|transcript|gen|epigen|pan-?gen|phospho-?prote)omics?\b(?! core)|\bomics\b|systems biolog"
        r"|structural bioinf|chem-?informatic|statistical genetic|population genomic|nextflow|snakemake|bioconductor"
        r"|beräkningsbiolog|biostatistik|genomik", re.I),
    NGS: re.compile(
        r"\bngs\b|next[- ]gen(?:eration)? sequencing|\bsequencing\b(?! batch)|rna-?seq|sc-?rna|chip-?seq|atac-?seq|single[- ]cell"
        r"|spatial (?:transcriptom|omics|biology)|long[- ]read|nanopore|metagenom|metabarcod|amplicon|genom(?:e|ic)s?\b"
        r"|transcriptom|epigenom|variant (?:call|effect|interpret|analy)|microbiome|sekvensering", re.I),
    LLM: re.compile(
        r"\bllms?\b|large language model|language models?\b|agentic|\bai agents?\b|\bmulti-?agent\b|generative (?:ai|model|bio|genom)"
        r"|foundation models?|\bgen ?ai\b|prompt engineer|retrieval[- ]augmented|\brag\b(?= (?:pipeline|system|engineer))"
        r"|stora språkmodeller", re.I),
    AI: re.compile(
        r"machine learning|deep learning|artificial intelligence|neural network|\bmlops\b|\bml (?:engineer|scientist|research)"
        r"|(?:data|applied|research) scientist|data science|computer vision|protein (?:design|language)|virtual cell"
        r"|maskininlärning|artificiell intelligens", re.I),
}
_AI_WORD = re.compile(r"\bAI\b|\bML\b")  # case-sensitive on purpose

# Used to tell a biology-flavoured AI job from, say, ML for power grids.
LIFE_SCI = re.compile(
    r"\bbio\w|genom|genetic|protein|cell\b|cellular|cancer|onco|disease|drug|pharma|clinical|medic|health"
    r"|patient|microb|immun|neuro|plant|crop|veterin|life science|livsvetenskap", re.I)

LEVELS = [
    ("PhD", re.compile(r"\bph\.?\s?d\b(?!\s*(?:required|level))[^/]{0,25}(?:student|position|candidate|studentship|fellow|opportunit|program|in\b)"
                       r"|doctoral (?:student|candidate|position|researcher)|doktorand|studentship|early stage researcher", re.I)),
    ("Postdoc", re.compile(r"post-?\s?doc|research fellow|postdoktor", re.I)),
    ("Faculty / PI", re.compile(r"professor|lecturer|faculty|group leader|principal investigator|tenure|universitetslektor|\bchair\b", re.I)),
    ("Internship / trainee", re.compile(r"\bintern(?:ship)?\b|trainee|working student", re.I)),
]


def topics_in(text):
    found = [name for name, rx in TOPICS.items() if rx.search(text)]
    if AI not in found and _AI_WORD.search(text):
        found.append(AI)
    return found


def level_of(title):
    # A postdoc ad often mentions a PhD, so check postdoc before PhD.
    for name in ("Postdoc", "PhD", "Faculty / PI", "Internship / trainee"):
        if dict(LEVELS)[name].search(title):
            return name
    return "Staff / industry"


def classify(title, text=""):
    """Return (topics, relevance): relevance is 'strong', 'weak' or None.

    strong = the title is on topic, or the summary names bioinformatics work.
    weak   = only a passing match. The site hides these unless asked.
    None   = nothing on topic at all.
    """
    in_title = topics_in(title)
    in_text = topics_in(text) if text else []
    topics = list(dict.fromkeys(in_title + in_text))
    if not topics:
        return [], None
    if in_title == [AI] and not LIFE_SCI.search(f"{title} {text}"):
        return topics, "weak"
    return topics, "strong" if in_title or BIO in in_text else "weak"
