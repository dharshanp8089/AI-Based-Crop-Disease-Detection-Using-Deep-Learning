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
    "Potato___healthy": {
        "display_name": "Potato Healthy",
        "crop": "Potato",
        "is_healthy": True,
        "pathogen_or_cause": "None detected (normal healthy potato foliage)",
        "description": (
            "The potato leaf appears healthy with uniform green coloration and no "
            "concentric blight lesions or water-soaked necrotic patches."
        ),
        "symptoms": [
            "Uniform green leaflets with intact margins and normal turgor.",
            "No dark concentric target rings or white downy sporulation underneath.",
        ],
        "preventive_measures": [
            "Plant certified disease-free seed tubers from approved sources.",
            "Maintain well-drained ridges and proper earthing-up to shield tubers.",
            "Follow weather advisories for early/late blight during cool humid spells.",
        ],
        "management_recommendations": [
            "Continue weekly AESA field scouting and balanced NPK + potassium nutrition.",
        ],
        "expert_note": (
            "Preliminary AI screening only. Continue routine inspection especially during cool, foggy weather."
        ),
    },
    "Potato___Early_blight": {
        "display_name": "Potato Early Blight",
        "crop": "Potato",
        "is_healthy": False,
        "pathogen_or_cause": "Fungus (Alternaria solani)",
        "description": (
            "Early blight causes angular brown-to-black necrotic leaf spots with concentric rings, "
            "reducing photosynthetic leaf area and tuber yield."
        ),
        "symptoms": [
            "Small brown-to-black angular/oval lesions starting on older lower leaves.",
            "Characteristic concentric target-board rings often bordered by yellowing.",
            "Progressive lower-leaf drying and defoliation.",
        ],
        "preventive_measures": [
            "Use certified disease-free seed tubers and practice 2–3 year rotation.",
            "Maintain balanced nitrogen and potassium fertilization to avoid premature stress.",
            "Remove and destroy infected crop residues after harvest.",
        ],
        "management_recommendations": [
            "General prevention: avoid nutrient stress and overhead irrigation on lower foliage.",
            "Expert-approved treatment: follow current CIBRC-approved fungicides and consult your local KVK.",
        ],
        "expert_note": (
            "Confirm diagnosis with an agricultural officer before spraying and strictly observe PHI days."
        ),
    },
    "Potato___Late_blight": {
        "display_name": "Potato Late Blight",
        "crop": "Potato",
        "is_healthy": False,
        "pathogen_or_cause": "Oomycete / Water Mold (Phytophthora infestans)",
        "description": (
            "Late blight is a fast-spreading, destructive disease favored by cool, humid, foggy weather "
            "that can defoliate potato fields and rot underground tubers."
        ),
        "symptoms": [
            "Water-soaked pale green lesions turning purple-brown to black on leaves and stems.",
            "White downy sporulation visible on the lower leaf surface in cool, moist conditions.",
            "Stems may blacken and snap; tubers develop reddish-brown firm rot.",
        ],
        "preventive_measures": [
            "Plant ICAR-CPRI / TNAU locally adapted tolerant varieties (e.g., Kufri Jyoti / regional cultivars).",
            "Make heavy ridges (earthing-up) and cut/kill haulms 2–3 weeks before harvest.",
            "Ensure well-drained fields and sort out blighted tubers prior to storage.",
        ],
        "management_recommendations": [
            "General prevention: act immediately on cool-humid blight forecasts and remove infected cull piles.",
            "Expert-approved treatment: use only current CIBRC fungicides registered for Potato Late Blight.",
        ],
        "expert_note": (
            "Late blight escalates rapidly in fog/rain. Consult your local KVK immediately at onset."
        ),
    },
    "Chilli___Healthy_Leaf": {
        "display_name": "Chilli Healthy Leaf",
        "crop": "Chilli",
        "is_healthy": True,
        "pathogen_or_cause": "None detected (normal healthy Indian hot chilli foliage)",
        "description": "The chilli leaf appears healthy with uniform green color and no necrotic spots, curling, or chlorosis.",
        "symptoms": [
            "Uniform green lamina without water-soaked spots, grey-centered lesions, or leaf curling.",
        ],
        "preventive_measures": [
            "Raise seedlings under 40–50 mesh insect-proof nursery nets.",
            "Install yellow/blue sticky traps and border barrier crops (maize/sorghum).",
            "Use drip/root-zone irrigation and avoid consecutive chilli/onion plantings.",
        ],
        "management_recommendations": [
            "Continue weekly AESA scouting for thrips, whiteflies, and early leaf spots.",
        ],
        "expert_note": "General preventive care only.",
    },
    "Chilli___Bacterial_Spot": {
        "display_name": "Chilli Bacterial Spot",
        "crop": "Chilli",
        "is_healthy": False,
        "pathogen_or_cause": "Infectious Bacterium (Xanthomonas vesicatoria)",
        "description": "Water-soaked bacterial leaf spots that turn dark brown and necrotic, spreading quickly in warm rainy weather.",
        "symptoms": [
            "Small water-soaked angular leaf spots bounded by veins turning dark brown to black.",
            "Premature leaf yellowing and defoliation under warm humid spells.",
        ],
        "preventive_measures": [
            "Use certified pathogen-free seeds and destroy infected crop residues.",
            "Avoid working in wet chilli rows and shift from sprinkler to root-zone irrigation.",
        ],
        "management_recommendations": [
            "General prevention: isolate affected plants and practice non-solanaceous crop rotation.",
            "Expert-approved treatment: follow only verified CIBRC bactericide/botanical labels with exact PHI.",
        ],
        "expert_note": "Do not confuse bacterial spots with fungal Cercospora spots or nutrient chlorosis; confirm with a KVK specialist.",
    },
    "Chilli___Cercospora_Leaf_Spot": {
        "display_name": "Chilli Cercospora Leaf Spot",
        "crop": "Chilli",
        "is_healthy": False,
        "pathogen_or_cause": "Infectious Fungus (Cercospora capsici)",
        "description": "Fungal frog-eye leaf spot featuring circular spots with light grey centers and dark brown margins.",
        "symptoms": [
            "Circular spots with light grey centers and dark brown borders ('frog-eye' lesions) on leaves.",
            "Spots coalesce and trigger premature leaf drop.",
        ],
        "preventive_measures": [
            "Rotate crops away from chilli/tomato and destroy post-harvest debris.",
            "Use clean seed and avoid overcrowding/high canopy humidity.",
        ],
        "management_recommendations": [
            "General prevention: prune severely blighted lower leaves and sanitize bunds.",
            "Expert-approved treatment: follow verified CIBRC fungicides with exact PHI.",
        ],
        "expert_note": "Cercospora leaf spot can visually resemble bacterial spot or early viral yellowing; confirm with your local KVK.",
    },
    "Chilli___Curl_Virus": {
        "display_name": "Chilli Curl Virus",
        "crop": "Chilli",
        "is_healthy": False,
        "pathogen_or_cause": "Infectious Virus (Chilli Leaf Curl Begomovirus — Whitefly-transmitted)",
        "description": "Viral disease causing upward/downward leaf curling, puckering, shortened internodes, and flower/fruit drop.",
        "symptoms": [
            "Severely curled, crinkled, small deformed leaves with shortened internodes and bushy stunting.",
            "Flower buds drop and pollen viability drops sharply.",
        ],
        "preventive_measures": [
            "Raise seedlings under 40–50 mesh nylon net and use maize/sorghum barrier borders.",
            "Rogue out (uproot and bury/burn) virus-infected plants early and install sticky traps.",
        ],
        "management_recommendations": [
            "Viral diseases have NO direct chemical cure; do not spray fungicides for a virus.",
            "Manage insect vectors only when threshold is crossed using verified CIBRC labels.",
        ],
        "expert_note": "Chilli leaf curling can also result from thrips or broad mites; verify vector cause with your KVK before spraying.",
    },
    "Chilli___Nutrition_Deficiency": {
        "display_name": "Chilli Nutrition Deficiency",
        "crop": "Chilli",
        "is_healthy": False,
        "pathogen_or_cause": "Non-infectious Abiotic / Nutrient Stress (NOT a pathogen)",
        "description": "Physiological yellowing, interveinal chlorosis, or leaf margin scorching caused by soil nutrient imbalance or uptake stress.",
        "symptoms": [
            "Uniform or interveinal chlorosis, pale leaves, or marginal scorching without fungal spores or water-soaked bacterial ooze.",
        ],
        "preventive_measures": [
            "Conduct soil and leaf tissue testing to identify exact N, K, Mg, Fe, or Zn deficiency.",
            "Apply balanced FYM + soil-test-based fertilizers and maintain consistent soil moisture.",
        ],
        "management_recommendations": [
            "DO NOT apply fungicides, bactericides, or antibiotics — this is non-infectious nutrient stress.",
            "Consult your local KVK for crop-stage micronutrient or fertigation schedules.",
        ],
        "expert_note": "Antimicrobial sprays cannot fix nutrient deficiencies and waste farmer resources.",
    },
    "Chilli___White_spot": {
        "display_name": "Chilli White Spot",
        "crop": "Chilli",
        "is_healthy": False,
        "pathogen_or_cause": "Foliar Lesion / White Spot Condition (Verify cause via KVK inspection)",
        "description": "Pale whitish foliar spots/bleaching whose exact biotic vs. abiotic cause requires local field confirmation.",
        "symptoms": [
            "Small whitish-pale spots or stippled bleached patches across the leaf surface.",
        ],
        "preventive_measures": [
            "Inspect leaf undersides for sucking pests (thrips/mites) or sunscald stress.",
            "Maintain balanced irrigation and clean field hygiene.",
        ],
        "management_recommendations": [
            "No CIBRC chemical spray is verified specifically for generic Chilli White Spot; consult your local KVK.",
        ],
        "expert_note": "Confirm whether white spots are thrips feeding scars, powdery mildew onset, or abiotic sunscald before spraying.",
    },
    "Rice___Bacterial_Leaf_Blight": {
        "display_name": "Rice Bacterial Leaf Blight",
        "crop": "Rice",
        "is_healthy": False,
        "pathogen_or_cause": "Bacterium (Xanthomonas oryzae pv. oryzae)",
        "description": (
            "A serious bacterial vascular disease of paddy causing seedling wilt (kresek) and long straw-yellow "
            "marginal leaf streaks in warm, humid monsoon conditions."
        ),
        "symptoms": [
            "Water-soaked translucent stripes along leaf margins with wavy edges.",
            "Lesions elongate, turn yellow to straw-white, and dry out; milky bacterial ooze may appear at dawn.",
            "Can be confused visually with Rice Tungro Virus in field photos; verify field symptoms carefully.",
        ],
        "preventive_measures": [
            "Grow TNAU/ICAR resistant varieties and use disease-free certified seed.",
            "Avoid excess nitrogen top-dressing and drain standing water during outbreaks.",
            "Remove weed hosts and rice stubbles from bunds.",
        ],
        "management_recommendations": [
            "Seedling root dip / foliar bio-control with verified CIBRC Pseudomonas fluorescens 2.0% AS or Bacillus subtilis 2.0% AS.",
            "Verified Rice Blast & Sheath Blight are unsupported by this 4-class Rice model — verify severe outbreaks at your local KVK.",
        ],
        "expert_note": "Distinct from Rice Tungro Virus (no bacterial ooze in Tungro) and Rice Blast (diamond-shaped lesions — unsupported here).",
    },
    "Rice___Brown_Spot": {
        "display_name": "Rice Brown Spot",
        "crop": "Rice",
        "is_healthy": False,
        "pathogen_or_cause": "Fungus (Helminthosporium oryzae / Bipolaris oryzae; Teleomorph: Cochliobolus miyabeanus)",
        "description": (
            "A fungal disease closely linked to nutrient-deficient or moisture-stressed paddy soils, forming sesame-seed "
            "brown oval spots with yellow halos on leaves and glumes."
        ),
        "symptoms": [
            "Small dark-brown dots enlarging into oval or sesame-seed shaped lesions with light centers and yellow halos.",
            "Severe infection causes leaf scorching and dark velvety discoloration on panicles/grains.",
        ],
        "preventive_measures": [
            "Correct potassium, zinc, and nitrogen soil deficiencies based on soil testing.",
            "Treat healthy seed before sowing and avoid moisture stress.",
        ],
        "management_recommendations": [
            "Prioritize balanced soil fertility and seed hygiene alongside CIBRC-registered Rice Brown Spot fungicides.",
            "Note: Rice Blast and Sheath Blight are unsupported by the current 4-class Rice model.",
        ],
        "expert_note": "Persistent Brown Spot often signals underlying nutrient deficiency or poor soil health; verify soil status with your KVK.",
    },
    "Rice___Healthy_Leaf": {
        "display_name": "Rice Healthy Leaf",
        "crop": "Rice",
        "is_healthy": True,
        "pathogen_or_cause": "None (Healthy Paddy Foliage)",
        "description": "No Bacterial Leaf Blight streaks, Brown Spot halos, or Tungro orange-yellowing detected on the scanned leaf.",
        "symptoms": [
            "Clean green paddy leaf blade without wavy marginal blighting, sesame spots, or tip-downward yellowing.",
        ],
        "preventive_measures": [
            "Maintain weekly Agro-Ecosystem Analysis (AESA) scouting and balanced NPK + Zn nutrition.",
            "Note: Rice Blast and Sheath Blight are outside the current 4-class Rice model — inspect base stems and upper leaves visually.",
        ],
        "management_recommendations": [
            "No bactericide, fungicide, or vector spray is required for healthy foliage.",
        ],
        "expert_note": "Healthy screening is limited to the 4 supported Rice classes (BLB, Brown Spot, Healthy, Tungro Virus).",
    },
    "Rice___Tungro_Virus": {
        "display_name": "Rice Tungro Virus",
        "crop": "Rice",
        "is_healthy": False,
        "pathogen_or_cause": "Viral Complex (Rice Tungro Bacilliform Virus + Rice Tungro Spherical Virus; Vector: Green Leafhopper)",
        "description": (
            "A destructive viral disease complex transmitted by Green Leafhoppers (Nephotettix virescens). "
            "There is NO direct chemical cure for virus-infected rice hills."
        ),
        "symptoms": [
            "Yellow to orange-yellow leaf discoloration starting from leaf tips and progressing downward.",
            "Pronounced plant stunting, reduced tillering, and delayed incomplete panicle emergence.",
            "Can overlap visually with Bacterial Leaf Blight yellowing in field images; lacks bacterial dew ooze.",
        ],
        "preventive_measures": [
            "No chemical cures viral infection — rogue infected hills gently after controlling leafhopper vectors.",
            "Synchronize planting across neighboring fields and clear grassy weed hosts around bunds.",
        ],
        "management_recommendations": [
            "Use iodine-potassium iodide morning leaf streak screening with local extension staff or KVK to confirm Tungro vs. BLB or N-deficiency.",
            "Apply CIBRC-registered Green Leafhopper vector insecticides only when ETL is exceeded.",
        ],
        "expert_note": "Viral disease — DO NOT apply fungicides or antibiotics claiming a viral cure; focus strictly on resistant varieties, roguing, and vector management.",
    },
    "Cotton___Bacterial_Blight": {
        "display_name": "Cotton Bacterial Blight",
        "display_name_ta": "பருத்தி பாக்டீரியா இலை கருகல்",
        "crop": "Cotton",
        "is_healthy": False,
        "condition_category": "infectious_bacterial",
        "pathogen_or_cause": "Infectious Bacterium (Xanthomonas citri pv. malvacearum)",
        "pathogen_or_cause_ta": "தொற்று பாக்டீரியா (Xanthomonas citri pv. malvacearum)",
        "description": (
            "Infectious bacterial leaf spot / angular leaf spot causing water-soaked vein-delimited angular "
            "lesions that turn dark brown-black and may progress to vein blight and black arm symptoms."
        ),
        "description_ta": (
            "இலை நரம்புகளுக்கு இடையே நீர் கோர்த்த கோணப் புள்ளிகளை உருவாக்கி கரும்பழுப்பு நிறமாக மாற்றும் "
            "தொற்று பாக்டீரியா நோய்."
        ),
        "symptoms": [
            "Water-soaked translucent angular spots bounded by small leaf veins.",
            "Lesions darken to reddish-brown/black along veins (vein blight) and cause premature shedding.",
        ],
        "symptoms_ta": [
            "சிறிய இலை நரம்புகளுக்கு இடையே நீர் கோர்த்த கோணப் புள்ளிகள் தோன்றும்.",
            "புள்ளிகள் கரும்பழுப்பு/கருப்பு நிறமாக மாறி இலை உதிர்வை ஏற்படுத்தும்.",
        ],
        "preventive_measures": [
            "Sow acid-delinted disease-free certified seed and practice 2–3 year crop rotation.",
            "Avoid overhead sprinkler irrigation and working in wet cotton canopies.",
        ],
        "management_recommendations": [
            "No CIBRC chemical label claim has been activated for Cotton yet; consult your local KVK before spraying.",
        ],
        "expert_note": "Infectious bacterial disease — fungicides for fungal spots do not control bacteria.",
    },
    "Cotton___Curl_Virus": {
        "display_name": "Cotton Curl Virus",
        "display_name_ta": "பருத்தி இலை சுருள் வைரஸ்",
        "crop": "Cotton",
        "is_healthy": False,
        "condition_category": "infectious_viral",
        "pathogen_or_cause": "Viral Disease (Cotton Leaf Curl Virus complex; Whitefly vector Bemisia tabaci)",
        "pathogen_or_cause_ta": "வைரஸ் நோய் (வெள்ளை ஈ மூலம் பரவும் பருத்தி இலை சுருள் வைரஸ்)",
        "description": (
            "A serious viral disease transmitted by whiteflies causing upward/downward leaf curling, vein "
            "thickening, and cup-shaped enations. There is NO direct chemical cure for virus-infected plants."
        ),
        "description_ta": (
            "வெள்ளை ஈ மூலம் பரவும் வைரஸ் நோய்; இலை சுருட்டுதல் மற்றும் நரம்பு தடித்தலை ஏற்படுத்தும். "
            "வைரஸ் தாக்கிய செடிகளுக்கு நேரடி இரசாயனக் குணப்படுத்தும் மருந்து இல்லை."
        ),
        "symptoms": [
            "Upward or downward cupping/curling of young leaves with darkened thickened veins.",
            "Leaf-like outgrowths (enations) on leaf undersides and stunted plant growth.",
        ],
        "symptoms_ta": [
            "இளம் இலைகள் மேல் அல்லது கீழ்நோக்கி சுருண்டு நரம்புகள் தடித்து அடர் பச்சையாகத் தோன்றும்.",
            "இலையின் அடிப்பகுதியில் சிறிய வளர்ச்சிகள் மற்றும் செடி வளர்ச்சி குன்றுதல் ஏற்படும்.",
        ],
        "preventive_measures": [
            "No chemical cures viral infection — rogue infected plants and clear weed hosts (Abutilon/Sida).",
            "Monitor whiteflies with yellow sticky traps and grow CLCuV-tolerant hybrids.",
        ],
        "management_recommendations": [
            "Cotton CIBRC whitefly vector labels are pending review; confirm ETL and vector management with KVK.",
        ],
        "expert_note": "Viral disease — DO NOT spray fungicides or antibiotics claiming a direct viral cure.",
    },
    "Cotton___Healthy_Leaf": {
        "display_name": "Cotton Healthy Leaf",
        "display_name_ta": "ஆரோக்கியமான பருத்தி இலை",
        "crop": "Cotton",
        "is_healthy": True,
        "condition_category": "healthy",
        "pathogen_or_cause": "None (Healthy Cotton Foliage)",
        "pathogen_or_cause_ta": "எதுவுமில்லை (ஆரோக்கியமான பருத்தி இலை)",
        "description": "Healthy green cotton leaf without bacterial lesions, curl virus symptoms, jassid hopperburn, reddening, or herbicide cupping.",
        "description_ta": "நோய் புள்ளிகள், இலை சுருட்டுதல், தத்துப்பூச்சி சேதம் அல்லது சிவத்தல் இல்லாத ஆரோக்கியமான பருத்தி இலை.",
        "symptoms": [
            "Uniform healthy green lamina with normal palmate lobes and intact veins.",
        ],
        "symptoms_ta": [
            "சீரான பச்சை நிறம் மற்றும் இயல்பான நரம்புகளுடன் கூடிய ஆரோக்கியமான இலை.",
        ],
        "preventive_measures": [
            "Continue weekly AESA scouting for sucking pests, balanced nutrition, and field hygiene.",
        ],
        "management_recommendations": [
            "No treatment required — avoid prophylactic sprays to preserve natural enemies.",
        ],
        "expert_note": "Healthy cotton foliage; no chemical treatment is required.",
    },
    "Cotton___Herbicide_Growth_Damage": {
        "display_name": "Cotton Herbicide Growth Damage",
        "display_name_ta": "பருத்தி களைக்கொல்லி வளர்ச்சிப் பாதிப்பு",
        "crop": "Cotton",
        "is_healthy": False,
        "condition_category": "abiotic_chemical_injury",
        "pathogen_or_cause": "Abiotic Chemical Injury (Hormonal / Phenoxy or Drift Herbicide Phytotoxicity)",
        "pathogen_or_cause_ta": "உயிரற்ற இரசாயனப் பாதிப்பு (களைக்கொல்லி காற்றுப் பரவல் / தவறான தெளிப்பு)",
        "description": (
            "Non-infectious abiotic leaf distortion caused by accidental herbicide spray drift (such as 2,4-D) "
            "or contaminated sprayer tanks, producing strapped, fan-shaped, or parallel-veined leaves."
        ),
        "description_ta": (
            "களைக்கொல்லி மருந்து காற்றில் அடித்து வருவதாலோ அல்லது சுத்தமற்ற தெளிப்பான் மூலமோ ஏற்படும் "
            "தொற்றற்ற வளர்ச்சிப் பாதிப்பு; இலைகள் குறுகலாகவும் விசிறி வடிவிலும் மாறும்."
        ),
        "symptoms": [
            "Strapping, leaf narrowing, elongated finger-like lobes, and parallel venation distortion.",
            "Distinguished from Curl Virus by strapped leaf margins and absence of leaf-underside enations.",
        ],
        "symptoms_ta": [
            "இலைகள் குறுகி விரல் போல் நீண்டும், நரம்புகள் இணையான வடிவிலும் உருமாறும்.",
            "வைரஸ் சுருட்டலில் உள்ள அடிப்பகுதி தடிப்பு இதில் இருக்காது.",
        ],
        "preventive_measures": [
            "Dedicate separate sprayers for herbicides or triple-rinse tanks thoroughly before cotton sprays.",
            "Avoid spraying non-selective or auxin herbicides near cotton during windy hours.",
        ],
        "management_recommendations": [
            "Non-infectious chemical injury — DO NOT spray fungicides or bactericides.",
            "Provide light irrigation and foliar nutrition support if growing point remains viable; confirm via KVK.",
        ],
        "expert_note": "Abiotic injury — antimicrobial pesticides are ineffective and must not be applied.",
    },
    "Cotton___Leaf_Hopper_Jassids": {
        "display_name": "Cotton Leaf Hopper (Jassids)",
        "display_name_ta": "பருத்தி தத்துப்பூச்சி (ஜாசிட்) சேதம்",
        "crop": "Cotton",
        "is_healthy": False,
        "condition_category": "insect_pest_damage",
        "pathogen_or_cause": "Sucking Insect Pest Damage (Cotton Leafhopper / Jassid — Amrasca biguttula biguttula)",
        "pathogen_or_cause_ta": "சாறு உறிஞ்சும் பூச்சித் தாக்குதல் (பருத்தி பச்சைத் தத்துப்பூச்சி)",
        "description": (
            "Sap-sucking insect damage where leafhoppers feed on leaf undersides, causing marginal yellowing, "
            "downward cupping, and brick-red hopperburn necrosis."
        ),
        "description_ta": (
            "இலையின் அடிப்பகுதியில் தத்துப்பூச்சிகள் சாறு உறிஞ்சுவதால் இலை விளிம்புகள் மஞ்சளாகி கீழ்நோக்கி "
            "வளைந்து செங்கல்-சிவப்பு நிறத்தில் கருகும்."
        ),
        "symptoms": [
            "Pale yellowing along leaf margins turning brick-red to brown (hopperburn) with downward curling.",
            "Wedge-shaped green nymphs/adults moving sideways on lower leaf surfaces.",
        ],
        "symptoms_ta": [
            "இலை விளிம்புகள் மஞ்சளாகி கீழ்நோக்கி மடிந்து செங்கல்-சிவப்பு நிறத்தில் காய்ந்துவிடும்.",
            "இலையின் அடிப்பகுதியில் பக்கவாட்டில் நகரும் சிறிய பச்சைத் தத்துப்பூச்சிகள் காணப்படும்.",
        ],
        "preventive_measures": [
            "Prefer hairy/jassid-tolerant cotton hybrids and conserve coccinellid/chrysoperla predators.",
            "Scout 20 plants/acre; avoid excess nitrogen that invites sap-sucking pests.",
        ],
        "management_recommendations": [
            "Confirm nymph count against state ETL (~2 nymphs/leaf) before interventions; Cotton CIBRC labels await approval.",
        ],
        "expert_note": "Insect pest injury (not a fungal/bacterial infection); fungicides will not stop hopperburn.",
    },
    "Cotton___Leaf_Redding": {
        "display_name": "Cotton Leaf Redding (Reddening)",
        "display_name_ta": "பருத்தி இலை சிவப்பு நோய் (லால்யா)",
        "crop": "Cotton",
        "is_healthy": False,
        "condition_category": "physiological_condition",
        "pathogen_or_cause": "Physiological Condition (Nutrient imbalance / Mg-N-K stress, waterlogging, cool night stress, or severe jassid feeding — requires diagnosis)",
        "pathogen_or_cause_ta": "உடலியல் நிலை (மக்னீசியம்/தழைச்சத்து குறைபாடு, நீர் தேக்கம், குளிர் அல்லது தத்துப்பூச்சி அழுத்தம் — கள ஆய்வு தேவை)",
        "description": (
            "Physiological anthocyanin reddening (often called Lalya) across mature cotton leaves triggered by "
            "magnesium/nitrogen/potassium deficiency, root waterlogging, boll-load demand, or sucking-pest stress."
        ),
        "description_ta": (
            "மக்னீசியம்/தழைச்சத்து/சாம்பல் சத்துக் குறைபாடு, வேர் நீர் தேக்கம், காய்ப்பிடிப்பு அழுத்தம் "
            "அல்லது பூச்சித் தாக்குதலால் இலைகளில் ஏற்படும் சிவப்பு நிறமாற்றம்; துல்லியக் கள ஆய்வு தேவை."
        ),
        "symptoms": [
            "Bronze to bright crimson-red discoloration spreading between veins from leaf margins inward.",
            "Often prominent on older leaves during peak boll development.",
        ],
        "symptoms_ta": [
            "இலை விளிம்புகளிலிருந்து உள்நோக்கி நரம்புகளுக்கு இடையே வெண்கல-சிவப்பு நிறமாற்றம் தோன்றும்.",
            "காய் பிடிக்கும் பருவத்தில் முதிர்ந்த இலைகளில் அதிகம் காணப்படும்.",
        ],
        "preventive_measures": [
            "Ensure proper field drainage and balanced NPK + Magnesium / micronutrient nutrition via soil test.",
            "Inspect leaf undersides to rule out severe jassid/mite damage triggering anthocyanin buildup.",
        ],
        "management_recommendations": [
            "Physiological condition requiring soil, moisture, and pest diagnosis at your local KVK rather than blind fungicide sprays.",
        ],
        "expert_note": "Physiological condition — diagnose underlying nutritional, drainage, or sucking-pest trigger before applying chemicals.",
    },
    "Cotton___Leaf_Variegation": {
        "display_name": "Cotton Leaf Variegation",
        "display_name_ta": "பருத்தி இலை நிறமாற்றத் திட்டு (வரித் தோற்றம்)",
        "crop": "Cotton",
        "is_healthy": False,
        "condition_category": "variegation_condition",
        "pathogen_or_cause": "Leaf Variegation Pattern (Genetic chimerism, physiological chlorophyll/nutrient stress, or stress-related sectoring — do not assume infectious)",
        "pathogen_or_cause_ta": "இலை நிறத் திட்டு நிலை (மரபணு மாறுபாடு, பச்சையம்/ஊட்டச்சத்து குறைபாடு அல்லது அழுத்தம் — தொற்று நோயாகக் கருத வேண்டாம்)",
        "description": (
            "Irregular white, cream, or pale-yellow sectors and mottling on cotton leaves. Often non-infectious "
            "(genetic variegation or physiological/trace-element stress); do NOT assume infectious spread without lab/KVK confirmation."
        ),
        "description_ta": (
            "பருத்தி இலைகளில் வெள்ளை, வெளிர் மஞ்சள் அல்லது பச்சையமற்ற திட்டுகள் காணப்படும் நிலை. "
            "பெரும்பாலும் தொற்றற்ற மரபணு அல்லது ஊட்டச்சத்து காரணமாக இருக்கலாம்; உறுதி செய்யாமல் மருந்து தெளிக்க வேண்டாம்."
        ),
        "symptoms": [
            "Patchy pale-yellow, white, or light-green variegated sectors contrasting against normal green blade areas.",
            "Limited test support (only 17 held-out test images in SAR-CLD-2024); verify carefully in the field.",
        ],
        "symptoms_ta": [
            "பச்சை இலைப் பரப்பில் வெளிர் மஞ்சள் அல்லது வெள்ளை நிறத் திட்டுகள் காணப்படும்.",
            "தரவுத்தொகுப்பில் குறைந்த சோதனை மாதிரிகள் (17 படங்கள்) உள்ளதால் களத்தில் நேரடியாக உறுதி செய்யவும்.",
        ],
        "preventive_measures": [
            "Observe whether symptoms spread plant-to-plant or remain restricted to isolated sectors/branches.",
            "Maintain balanced micronutrient availability and record insect vector presence.",
        ],
        "management_recommendations": [
            "Do NOT assume infectious fungal or bacterial disease; seek KVK visual inspection before any chemical application.",
        ],
        "expert_note": "Treat as non-infectious physiological/variegation finding unless KVK confirms an active biotic/viral cause.",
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


def get_disease_info(raw_label: str, language: str = "en") -> dict[str, Any]:
    """
    Retrieve disease information by raw dataset label or display name.
    Supports optional bilingual fields (language='ta' or 'en') with safe fallback.
    """
    matched: dict[str, Any] | None = None
    if raw_label in DISEASE_DATABASE:
        matched = dict(DISEASE_DATABASE[raw_label])
    else:
        normalized_query = raw_label.strip().lower()
        for key, info in DISEASE_DATABASE.items():
            if (
                key.lower() == normalized_query
                or info["display_name"].lower() == normalized_query
            ):
                matched = dict(info)
                break

    if matched is None:
        fallback = dict(DEFAULT_DISEASE_INFO)
        fallback["display_name"] = raw_label.replace("___", " ").replace("_", " ")
        return fallback

    if language == "ta":
        for field in ("display_name", "pathogen_or_cause", "description", "symptoms"):
            ta_key = f"{field}_ta"
            if matched.get(ta_key):
                matched[field] = matched[ta_key]
    return matched
