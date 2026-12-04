"""
Agricultural reference information for supported Tomato leaf classes.

Important disclaimer:
    This module provides general educational information and non-chemical
    preventive practices based on standard agricultural extension guidelines.
    It intentionally omits pesticide dosages or prescriptive chemical recipes.
    Always confirm diagnosis and treatment plans with a qualified agronomist
    or local agricultural extension specialist.
"""

from typing import Any

DISEASE_DATABASE: dict[str, dict[str, Any]] = {
    "Tomato___healthy": {
        "display_name": "Tomato Healthy",
        "crop": "Tomato",
        "is_healthy": True,
        "pathogen_or_cause": "None detected (normal healthy foliage)",
        "description": (
            "The tomato leaf appears healthy with uniform green coloration and no "
            "characteristic spots, lesions, mottling, or pest damage."
        ),
        "symptoms": [
            "Uniform green leaf surface without necrotic or yellow lesions.",
            "Normal leaf shape without upward curling, wilting, or distortion.",
            "No visible fungal mold, powdery patches, or mite webbing.",
        ],
        "preventive_measures": [
            "Maintain consistent watering at the soil base rather than overhead.",
            "Space plants properly to ensure good airflow and reduce humidity.",
            "Inspect leaves weekly for early signs of spots, insects, or wilting.",
            "Use balanced soil nutrition and clean gardening tools.",
        ],
        "management_recommendations": [
            "Continue routine crop monitoring and preventive sanitation.",
            "Keep weeds cleared around the tomato beds to reduce pest reservoirs.",
        ],
        "expert_note": (
            "General crop care guidance only. If subtle stress or nutrient symptoms "
            "appear later, consult a local agricultural extension officer."
        ),
    },
    "Tomato___Bacterial_spot": {
        "display_name": "Tomato Bacterial Spot",
        "crop": "Tomato",
        "is_healthy": False,
        "pathogen_or_cause": "Bacterium (Xanthomonas spp.)",
        "description": (
            "Bacterial spot is a common tomato disease favored by warm, humid, and "
            "rainy weather. It spreads easily through splashing water, contaminated "
            "seeds, transplants, and handling wet plants."
        ),
        "symptoms": [
            "Small, water-soaked, dark brown to black circular spots on leaves.",
            "Spots may develop yellow halos and merge into larger blighted areas.",
            "Affected leaves often turn yellow and drop prematurely.",
            "Raised, scabby dark lesions can also appear on green fruit.",
        ],
        "preventive_measures": [
            "Use certified disease-free seeds and healthy transplants.",
            "Avoid overhead irrigation; water at the base of the plant.",
            "Do not work in the field when foliage is wet to prevent spread.",
            "Practice a 2-3 year crop rotation away from tomatoes and peppers.",
            "Remove and destroy severely infected plant debris after harvest.",
        ],
        "management_recommendations": [
            "General prevention: isolate affected plants early and sanitize tools.",
            "Expert-approved treatment: contact a local agricultural extension office "
            "or plant pathologist before applying bactericides or copper-based sprays.",
        ],
        "expert_note": (
            "Visual leaf spots can resemble other foliar diseases. Confirm with an "
            "agricultural specialist before starting chemical management."
        ),
    },
    "Tomato___Early_blight": {
        "display_name": "Tomato Early Blight",
        "crop": "Tomato",
        "is_healthy": False,
        "pathogen_or_cause": "Fungus (Alternaria solani / Alternaria tomatophila)",
        "description": (
            "Early blight is a widespread fungal disease that typically begins on "
            "older, lower leaves and progresses upward during warm, humid conditions."
        ),
        "symptoms": [
            "Dark brown to black lesions with distinct concentric rings ('target-board' pattern).",
            "Yellowing (chlorosis) surrounding the brown spots.",
            "Lower leaves wither, dry up, and drop early, exposing fruit to sunscald.",
        ],
        "preventive_measures": [
            "Mulch soil around plants to reduce soil-splash onto lower leaves.",
            "Prune lower leaves close to the soil and stake/cage plants for airflow.",
            "Water early in the day at the root zone so foliage stays dry.",
            "Rotate tomato crops with non-solanaceous plants for at least 2-3 years.",
            "Remove infected crop residues after the growing season.",
        ],
        "management_recommendations": [
            "General prevention: prune heavily spotted lower leaves using clean tools.",
            "Expert-approved treatment: consult an agronomist or local agricultural "
            "extension service for regionally approved fungicide options and timing.",
        ],
        "expert_note": (
            "Do not apply unverified chemical dosages. Seek guidance from a local "
            "extension specialist for confirmed Alternaria infections."
        ),
    },
    "Tomato___Late_blight": {
        "display_name": "Tomato Late Blight",
        "crop": "Tomato",
        "is_healthy": False,
        "pathogen_or_cause": "Oomycete / Water Mold (Phytophthora infestans)",
        "description": (
            "Late blight is a fast-spreading, destructive disease favored by cool, wet, "
            "and humid weather. It can rapidly defoliate tomato plants and rot fruit."
        ),
        "symptoms": [
            "Large, irregular, water-soaked pale green to dark brown patches on leaves.",
            "White, fuzzy mold growth on the underside of lesions in humid weather.",
            "Dark brown-to-black lesions on stems and firm, greasy rot on fruits.",
        ],
        "preventive_measures": [
            "Plant resistant tomato varieties when available in your region.",
            "Avoid overhead watering and ensure wide plant spacing for fast drying.",
            "Destroy volunteer tomato and potato plants that can harbor the pathogen.",
            "Inspect crops frequently during cool, rainy periods.",
        ],
        "management_recommendations": [
            "General prevention: immediately remove and bag infected leaves or plants "
            "(do not compost) to slow spread to neighboring crops.",
            "Expert-approved treatment: alert your local agricultural extension office "
            "promptly, as late blight requires coordinated regional management.",
        ],
        "expert_note": (
            "Late blight spreads very quickly. Confirm diagnosis immediately with a "
            "qualified plant health expert."
        ),
    },
    "Tomato___Leaf_Mold": {
        "display_name": "Tomato Leaf Mold",
        "crop": "Tomato",
        "is_healthy": False,
        "pathogen_or_cause": "Fungus (Passalora fulva, syn. Fulvia fulva)",
        "description": (
            "Tomato leaf mold primarily affects foliage in high-humidity environments "
            "such as greenhouses, polyhouses, and densely planted gardens."
        ),
        "symptoms": [
            "Pale green or yellowish diffuse spots on the upper surface of older leaves.",
            "Olive-green to grayish-purple velvety mold growth on the leaf underside.",
            "Leaves eventually curl, wither, and drop prematurely.",
        ],
        "preventive_measures": [
            "Improve ventilation and reduce relative humidity (especially in greenhouses).",
            "Space and prune plants to promote air circulation around foliage.",
            "Water at soil level early in the morning.",
            "Select leaf-mold-resistant cultivars where available.",
        ],
        "management_recommendations": [
            "General prevention: sanitize greenhouse structures and remove infected foliage.",
            "Expert-approved treatment: consult a horticulture advisor for safe, "
            "registered management products suitable for greenhouse or field production.",
        ],
        "expert_note": (
            "Environmental humidity control is critical alongside any expert-recommended "
            "crop protection plan."
        ),
    },
    "Tomato___Septoria_leaf_spot": {
        "display_name": "Tomato Septoria Leaf Spot",
        "crop": "Tomato",
        "is_healthy": False,
        "pathogen_or_cause": "Fungus (Septoria lycopersici)",
        "description": (
            "Septoria leaf spot is a common foliar fungal disease that usually starts "
            "on the lowest leaves after fruit set and spreads upward via splashing rain."
        ),
        "symptoms": [
            "Numerous small, circular spots (1-3 mm) with dark brown margins.",
            "Light gray or tan centers containing tiny black specks (pycnidia).",
            "Leaves turn yellow, brown, and fall off from the bottom of the plant upward.",
        ],
        "preventive_measures": [
            "Apply organic or plastic mulch to block spore splash from soil.",
            "Remove weeds in the nightshade family (e.g., horsenettle, black nightshade).",
            "Avoid overhead sprinklers and avoid handling wet plants.",
            "Rotate tomatoes away from the same plot for 2-3 years.",
        ],
        "management_recommendations": [
            "General prevention: carefully remove heavily infected lower leaves.",
            "Expert-approved treatment: seek advice from a local agricultural extension "
            "expert regarding approved protective sprays if spread threatens yield.",
        ],
        "expert_note": (
            "Septoria spots lack the concentric rings of Early Blight; verify with an "
            "agricultural specialist before treatment."
        ),
    },
    "Tomato___Spider_mites Two-spotted_spider_mite": {
        "display_name": "Tomato Spider Mites (Two-Spotted Spider Mite)",
        "crop": "Tomato",
        "is_healthy": False,
        "pathogen_or_cause": "Arachnid Pest (Tetranychus urticae)",
        "description": (
            "Two-spotted spider mites are tiny sap-sucking pests that thrive in hot, "
            "dry, and dusty conditions, causing stippling and leaf bronzing."
        ),
        "symptoms": [
            "Tiny yellow or white pinprick speckles (stippling) on upper leaf surfaces.",
            "Leaves develop a bronze, silvery, or dry scorched appearance.",
            "Fine silky webbing on leaf undersides and between stems during heavy infestations.",
        ],
        "preventive_measures": [
            "Keep plants adequately irrigated to reduce drought stress.",
            "Reduce dust around tomato beds and remove heavily infested weeds.",
            "Encourage natural predators such as predatory mites and lady beetles.",
            "Inspect leaf undersides regularly with a hand lens during hot weather.",
        ],
        "management_recommendations": [
            "General prevention: gently rinse leaf undersides with water in early stages "
            "and prune severely webbed leaves into sealed bags.",
            "Expert-approved treatment: consult an entomologist or extension officer "
            "for selective miticide or biological control recommendations.",
        ],
        "expert_note": (
            "Broad-spectrum insecticides can worsen spider mite outbreaks by killing "
            "beneficial predators. Always consult an expert first."
        ),
    },
    "Tomato___Target_Spot": {
        "display_name": "Tomato Target Spot",
        "crop": "Tomato",
        "is_healthy": False,
        "pathogen_or_cause": "Fungus (Corynespora cassiicola)",
        "description": (
            "Target spot is a fungal disease common in warm, humid climates that "
            "causes necrotic lesions on leaves, stems, and tomato fruits."
        ),
        "symptoms": [
            "Small pinpoint water-soaked spots expanding into brown lesions with faint rings.",
            "Pale yellow halo around older lesions; centers may crack or fall out.",
            "Severe infection causes yellowing and premature leaf drop.",
        ],
        "preventive_measures": [
            "Improve canopy airflow through pruning, staking, and wider spacing.",
            "Use drip irrigation instead of overhead watering.",
            "Remove crop debris after harvest and rotate with non-host crops.",
        ],
        "management_recommendations": [
            "General prevention: keep foliage dry and monitor lower canopy leaves.",
            "Expert-approved treatment: ask a local agricultural extension officer "
            "for region-specific recommendations, as Target Spot mimics Early Blight.",
        ],
        "expert_note": (
            "Target spot can look very similar to Early Blight or Bacterial Spot; "
            "laboratory or expert confirmation is recommended."
        ),
    },
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": {
        "display_name": "Tomato Yellow Leaf Curl Virus (TYLCV)",
        "crop": "Tomato",
        "is_healthy": False,
        "pathogen_or_cause": "Begomovirus transmitted by Whiteflies (Bemisia tabaci)",
        "description": (
            "TYLCV is a serious viral disease spread by sweetpotato whiteflies. "
            "Infected plants become severely stunted and produce very little fruit."
        ),
        "symptoms": [
            "Upward curling and cupping of young leaves toward the midrib.",
            "Yellowing along leaf margins and between veins.",
            "Markedly stunted growth, bushy appearance, and flower drop.",
        ],
        "preventive_measures": [
            "Use TYLCV-resistant tomato varieties when planting in affected areas.",
            "Use fine insect-proof netting in nurseries to protect seedlings from whiteflies.",
            "Control weeds around the field that host whiteflies and viruses.",
            "Use reflective mulches or yellow sticky traps for early whitefly monitoring.",
        ],
        "management_recommendations": [
            "General prevention: there is no chemical cure for viral infections; rogue "
            "(remove and bag) infected young plants early to protect healthy ones.",
            "Expert-approved treatment: consult an agricultural extension specialist "
            "for integrated whitefly vector management strategies.",
        ],
        "expert_note": (
            "Antibiotics and fungicides do not treat plant viruses. Confirm suspected "
            "viral symptoms with a plant health clinic."
        ),
    },
    "Tomato___Tomato_mosaic_virus": {
        "display_name": "Tomato Mosaic Virus (ToMV)",
        "crop": "Tomato",
        "is_healthy": False,
        "pathogen_or_cause": "Tobamovirus (Tomato mosaic virus)",
        "description": (
            "Tomato mosaic virus is a highly stable, mechanically transmitted virus "
            "spread easily through hands, tools, clothing, and contaminated seeds."
        ),
        "symptoms": [
            "Light and dark green mottled or mosaic patterns on leaves.",
            "Leaf distortion, narrowing ('fern-leaf' appearance), or curling.",
            "Reduced plant vigor and uneven ripening or internal browning on fruit.",
        ],
        "preventive_measures": [
            "Plant virus-resistant tomato cultivars and certified virus-free seed.",
            "Wash hands thoroughly with soap and sanitize tools before handling plants.",
            "Avoid using tobacco products near tomato plants (related viruses can spread).",
            "Remove and dispose of infected plant material rather than composting it.",
        ],
        "management_recommendations": [
            "General prevention: strict hygiene and roguing of symptomatic plants "
            "prevent mechanical spread to neighboring plants.",
            "Expert-approved treatment: viral infections cannot be cured chemically; "
            "consult an agricultural specialist to verify and manage sanitation.",
        ],
        "expert_note": (
            "Mosaic symptoms can sometimes resemble herbicide injury or nutrient stress. "
            "Confirm with an agricultural extension lab."
        ),
    },
}

DEFAULT_DISEASE_INFO: dict[str, Any] = {
    "display_name": "Unlisted Class",
    "crop": "Unknown",
    "is_healthy": False,
    "pathogen_or_cause": "Not available in local reference database.",
    "description": (
        "Detailed reference guidance for this specific class has not yet been added "
        "to the local agricultural knowledge base."
    ),
    "symptoms": ["Observe leaf discoloration, lesion shape, and pest presence carefully."],
    "preventive_measures": [
        "Isolate symptomatic plants until evaluated.",
        "Avoid overhead irrigation and sanitize pruning tools.",
    ],
    "management_recommendations": [
        "Consult a qualified agronomist or local agricultural extension office for "
        "confirmed identification and management advice."
    ],
    "expert_note": "Preliminary AI classification only; always verify with an expert.",
}


def get_disease_info(raw_label: str) -> dict[str, Any]:
    """
    Retrieve disease information by raw PlantVillage folder label or display name.
    Returns a copy of the matched record or a safe fallback if unlisted.
    """
    if raw_label in DISEASE_DATABASE:
        return dict(DISEASE_DATABASE[raw_label])

    normalized_query = raw_label.strip().lower()
    for key, info in DISEASE_DATABASE.items():
        if (
            key.lower() == normalized_query
            or info["display_name"].lower() == normalized_query
        ):
            return dict(info)

    fallback = dict(DEFAULT_DISEASE_INFO)
    fallback["display_name"] = raw_label.replace("___", " ").replace("_", " ")
    return fallback
