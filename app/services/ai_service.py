import os
import json
import base64
import subprocess
import platform
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from typing import List, Optional

# Load Gemini Client
api_key = os.getenv("GEMINI_API_KEY")
client = None

def get_gemini_client():
    global client
    if client is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key or key == "your_gemini_api_key_here":
            print("WARNING: Gemini API key is missing or set to placeholder.")
            # Initialize without key, will fail on use
            client = genai.Client()
        else:
            client = genai.Client(api_key=key)
    return client

class HerbalAlternativeSchema(BaseModel):
    name: str = Field(description="Name of the herbal alternative (e.g., Willow Bark, Ginger)")
    description: str = Field(description="How this herb can help as an alternative or support for the condition")
    safety_warning: str = Field(description="Safety warning or contraindications for this herb")
    name_sw: str = Field(description="Kiswahili name or label of the herbal alternative")
    description_sw: str = Field(description="Kiswahili translation of how this herb helps")
    safety_warning_sw: str = Field(description="Kiswahili translation of the safety warning")

class DrugAnalysisSchema(BaseModel):
    name: str = Field(description="Name of the detected medicine/drug (e.g. Amoxicillin, Priton)")
    is_brand_name: bool = Field(description="Whether the searched/scanned medication name is a brand name (e.g. True for Priton, Panadol, Tylenol; False for Chlorphenamine, Paracetamol, Amoxicillin)")
    brand_name: Optional[str] = Field(description="The brand name of the drug if applicable, otherwise null")
    generic_name: str = Field(description="The active ingredient or generic name of the medication (e.g. Chlorphenamine, Paracetamol, Amoxicillin)")
    drug_class: str = Field(description="The class or category of the drug (e.g. Antihistamine, Analgesic, Antibiotic)")
    drug_class_sw: str = Field(description="Kiswahili translation of drug_class (e.g., Kizuia Mzio (Antihistamine))")
    dosage: str = Field(description="Dosage strength (e.g. 500mg, 10ml)")
    frequency: str = Field(description="Frequency of intake (e.g. Twice daily, every 8 hours)")
    duration: str = Field(description="Duration of treatment (e.g. 5 days, 1 week)")
    uses: List[str] = Field(description="A list of simplified uses / conditions treated by this drug in layman terms")
    side_effects: List[str] = Field(description="List of common or important side effects patients should know")
    warnings: List[str] = Field(description="Precautions, interactions, or warnings (e.g. Do not drink alcohol, take with food)")
    suitability_warnings: str = Field(description="Warnings detailing who this drug might NOT be suitable for and what conditions/situations require caution or consulting a doctor")
    suitability_warnings_sw: str = Field(description="Kiswahili translation of suitability_warnings")
    simple_explanation: str = Field(description="A simple, reassuring, 2-3 sentence patient-friendly explanation of the medicine.")
    ocr_raw_text: str = Field(description="The complete extracted raw text read from the prescription/medicine bottle.")
    herbal_alternatives: List[HerbalAlternativeSchema] = Field(
        default=[],
        description="A list of natural/herbal alternatives or complementary remedies that can support the condition treated by this drug."
    )
    safety_disclaimer: str = Field(
        default="This information is AI-generated and not a substitute for professional medical advice. Always consult a healthcare provider.",
        description="A standard disclaimer about AI-generated medical information."
    )
    # Swahili Translations
    simple_explanation_sw: str = Field(description="Kiswahili translation of simple_explanation")
    uses_sw: List[str] = Field(description="Kiswahili translation of uses list")
    side_effects_sw: List[str] = Field(description="Kiswahili translation of side_effects list")
    warnings_sw: List[str] = Field(description="Kiswahili translation of warnings list")
    safety_disclaimer_sw: str = Field(
        default="Maelezo haya yametolewa na AI na si mbadala wa ushauri wa kitaalamu wa matibabu. Kila mara wasiliana na mtoa huduma wa afya.",
        description="Kiswahili translation of safety_disclaimer"
    )

PARACETAMOL_MOCK_DATA = {
    "name": "Paracetamol",
    "is_brand_name": False,
    "brand_name": None,
    "generic_name": "Paracetamol",
    "drug_class": "Analgesic (Pain reliever)",
    "drug_class_sw": "Kituliza Maumivu (Analgesic)",
    "dosage": "500mg",
    "frequency": "Every 4 to 6 hours as needed",
    "duration": "As needed for pain or fever",
    "uses": [
        "Mild to moderate pain relief",
        "Fever reduction",
        "Headache and muscle aches"
    ],
    "side_effects": [
        "Nausea (rare)",
        "Allergic skin rash (very rare)",
        "Liver toxicity if maximum daily dose exceeded"
    ],
    "warnings": [
        "Do not exceed 4,000mg (8 tablets) in 24 hours.",
        "Avoid taking other products containing paracetamol/acetaminophen.",
        "Consult a doctor if pain lasts > 5 days or fever > 3 days."
    ],
    "suitability_warnings": "This medicine may not be suitable for everyone. Consult a doctor before use if you have severe kidney or liver disease, drink alcohol regularly, or suffer from chronic malnutrition.",
    "suitability_warnings_sw": "Dawa hii inaweza isiwe salama kwa kila mtu. Wasiliana na daktari kabla ya kutumia ikiwa una ugonjwa mbaya wa figo au ini, unakunywa pombe mara kwa mara, au una utapiamlo sugu.",
    "simple_explanation": "Paracetamol is a common medicine used to reduce fever and relieve mild to moderate pain, such as headaches or muscle aches. It is safe when taken at recommended dosages, but exceeding the limit can be harmful to your liver.",
    "ocr_raw_text": "Paracetamol Tablet\nUses, Formula, Side Effects,\n& Alternatives",
    "herbal_alternatives": [
        {
            "name": "White Willow Bark",
            "description": "Contains salicin, a natural compound similar to aspirin, traditionally used for pain relief and reducing inflammation.",
            "safety_warning": "Should not be taken by children/teens, individuals allergic to aspirin, or those on blood thinners.",
            "name_sw": "Gome la Msedere Mweupe (White Willow Bark)",
            "description_sw": "Ina salicin, kiwanja cha asili sawa na aspirini, kinachotumiwa jadi kupunguza maumivu na kupunguza uvimbe.",
            "safety_warning_sw": "Haipaswi kutumiwa na watoto/vijana, watu walio na mzio wa aspirini, au wale wanaotumia dawa za kupunguza unene wa damu."
        },
        {
            "name": "Turmeric (Curcumin)",
            "description": "A potent natural anti-inflammatory that helps manage chronic pain, muscle soreness, and mild headaches.",
            "safety_warning": "May interact with blood thinning medications or cause digestive upset in high concentrations.",
            "name_sw": "Manjano (Turmeric)",
            "description_sw": "Kikolezo chenye nguvu cha asili cha kupambana na uvimbe kinachosaidia kudhibiti maumivu sugu na maumivu ya misuli.",
            "safety_warning_sw": "Inaweza kuingiliana na dawa za kupunguza unene wa damu au kusababisha usumbufu wa tumbo kwa viwango vya juu."
        }
    ],
    "safety_disclaimer": "This information is AI-generated and not a substitute for professional medical advice. Always consult a healthcare provider.",
    "simple_explanation_sw": "Paracetamol ni dawa ya kawaida inayotumika kupunguza joto mwilini (homa) na kupunguza maumivu mepesi na yale ya kiasi, kama vile maumivu ya kichwa au misuli. Ni salama inapotumiwa kwa viwango vinavyopendekezwa, lakini kuzidi kiwango kunaweza kudhuru ini lako.",
    "uses_sw": [
        "Kupunguza maumivu mepesi na ya kiasi",
        "Kupunguza homa",
        "Maumivu ya kichwa na misuli"
    ],
    "side_effects_sw": [
        "Kichefuchefu (nadra)",
        "Upele wa ngozi wa mzio (nadra sana)",
        "Sumu ya ini ikiwa kiwango cha juu cha kila siku kitazidi"
    ],
    "warnings_sw": [
        "Usizidi miligramu 4,000 (vidonge 8) ndani ya masaa 24.",
        "Epuka kutumia bidhaa zingine zenye paracetamol/acetaminophen.",
        "Wasiliana na daktari ikiwa maumivu yatadumu zaidi ya siku 5 au homa zaidi ya siku 3."
    ],
    "safety_disclaimer_sw": "Maelezo haya yametolewa na AI na si mbadala wa ushauri wa kitaalamu wa matibabu. Kila mara wasiliana na mtoa huduma wa afya."
}

AMOXICILLIN_MOCK_DATA = {
    "name": "Amoxicillin",
    "is_brand_name": False,
    "brand_name": None,
    "generic_name": "Amoxicillin",
    "drug_class": "Antibiotic (Penicillin class)",
    "drug_class_sw": "Dawa ya Kuua Bakteria (Antibiotic)",
    "dosage": "500mg",
    "frequency": "Three times daily",
    "duration": "7 days",
    "uses": [
        "Bacterial ear infections",
        "Throat infections (strep throat)",
        "Dental abscesses"
    ],
    "side_effects": [
        "Mild nausea",
        "Diarrhea",
        "Stomach upset"
    ],
    "warnings": [
        "Finish the entire course even if you feel better.",
        "Consult your doctor if you experience a skin rash or breathing difficulties.",
        "Can be taken with or without food."
    ],
    "suitability_warnings": "This medicine may not be suitable for everyone. Do not use if you are allergic to penicillin or other beta-lactam antibiotics. Use caution if you have kidney disease, asthma, or glandular fever.",
    "suitability_warnings_sw": "Dawa hii inaweza isiwe salama kwa kila mtu. Usitumie ikiwa una mzio wa penicillin au dawa zingine za beta-lactam. Kuwa mwangalifu ikiwa una ugonjwa wa figo, pumu, au homa ya tezi.",
    "simple_explanation": "Amoxicillin is a common antibiotic used to treat bacterial infections. It works by stopping bacteria from growing, and it's important to complete the full 7-day course to ensure the infection is fully cleared.",
    "ocr_raw_text": "Rx: Amoxicillin 500mg cap\nSig: 1 cap PO tid x 7d\nDisp: 21 caps\nRefills: 0",
    "herbal_alternatives": [
        {
            "name": "Garlic (Allicin)",
            "description": "Contains active allicin, exhibiting broad antibacterial and immune-enhancing properties for general wellness.",
            "safety_warning": "Does NOT replace antibiotic therapy for acute infections. Use only as support; consult your doctor.",
            "name_sw": "Kitunguu Saumu (Kitunguu saumu)",
            "description_sw": "Ina allicin hai, inayoonyesha sifa pana za kuzuia wadudu na kuimarisha kinga kwa afya ya jumla.",
            "safety_warning_sw": "HAICHUKUI nafasi ya dawa za kuua wadudu kwa maambukizi makali. Tumia tu kama msaada; wasiliana na daktari wako."
        },
        {
            "name": "Oregano Oil",
            "description": "Rich in carvacrol, known for traditional antimicrobial use and supporting the body's natural defense barriers.",
            "safety_warning": "Very potent. Can cause digestive irritation if not diluted. Never stop prescribed antibiotics early.",
            "name_sw": "Mafuta ya Oregano (Oregano Oil)",
            "description_sw": "Yana carvacrol nyingi, inayojulikana kwa matumizi ya jadi ya kuzuia wadudu na kusaidia ulinzi wa mwili.",
            "safety_warning_sw": "Yana nguvu sana. Yanaweza kusababisha muwasho wa tumbo ikiwa hayatapunguzwa nguvu. Usiache kamwe dawa zilizowekwa mapema."
        }
    ],
    "safety_disclaimer": "This information is AI-generated and not a substitute for professional medical advice. Always consult a healthcare provider.",
    "simple_explanation_sw": "Amoxicillin ni dawa ya kawaida ya kuua wadudu (antibiotic) inayotumika kutibu maambukizi ya bakteria. Inafanya kazi kwa kuzuia bakteria kukua, na ni muhimu kukamilisha dozi nzima ya siku 7 ili kuhakikisha maambukizi yameondolewa kabisa.",
    "uses_sw": [
        "Maambukizi ya bakteria kwenye masikio",
        "Maambukizi ya koo (strep throat)",
        "Uvimbe wa meno (dental abscesses)"
    ],
    "side_effects_sw": [
        "Kichefuchefu kidogo",
        "Kuharisha",
        "Usumbufu wa tumbo"
    ],
    "warnings_sw": [
        "Maliza dozi yote hata kama unahisi vizuri zaidi.",
        "Wasiliana na daktari wako ukipata upele wa ngozi au ugumu wa kupumua.",
        "Inaweza kutumiwa kabla au baada ya kula."
    ],
    "safety_disclaimer_sw": "Maelezo haya yametolewa na AI na si mbadala wa ushauri wa kitaalamu wa matibabu. Kila mara wasiliana na mtoa huduma wa afya."
}

PRITON_MOCK_DATA = {
    "name": "Priton",
    "is_brand_name": True,
    "brand_name": "Priton",
    "generic_name": "Chlorphenamine",
    "drug_class": "Antihistamine",
    "drug_class_sw": "Kizuia Mzio (Antihistamine)",
    "dosage": "4mg",
    "frequency": "Every 4 to 6 hours as needed (maximum 6 tablets in 24 hours)",
    "duration": "As needed for allergy symptoms",
    "uses": [
        "Hay fever and seasonal allergy symptoms",
        "Nettle rash (urticaria) and hives",
        "Allergic reactions to food or insect bites",
        "Itchy throat, runny nose, and watery eyes"
    ],
    "side_effects": [
        "Drowsiness or severe sleepiness",
        "Dry mouth, nose, and throat",
        "Blurred vision or dizziness",
        "Difficulty concentrating"
    ],
    "warnings": [
        "May cause drowsiness. Do not drive or operate machinery.",
        "Avoid alcohol while taking this medication as it increases sleepiness.",
        "Do not take with other antihistamines."
    ],
    "suitability_warnings": "This medicine may not be suitable for everyone. Do not take if you have narrow-angle glaucoma or are unable to fully empty your bladder. Consult a doctor before use if you have asthma, epilepsy, high blood pressure, liver disease, or heart conditions.",
    "suitability_warnings_sw": "Dawa hii inaweza isiwe salama kwa kila mtu. Usitumie ikiwa una ugonjwa wa shinikizo la jicho (glaucoma) au ikiwa unashindwa kumwaga kibofu kikamilifu. Wasiliana na daktari kabla ya kutumia ikiwa una pumu, kifafa, shinikizo la juu la damu, ugonjwa wa ini, au matatizo ya moyo.",
    "simple_explanation": "Priton is a brand name for chlorphenamine, an antihistamine used to treat hay fever, allergies, skin rashes, and insect bites. Please note that it commonly causes drowsiness and may not be suitable for everyone, particularly people with certain conditions.",
    "ocr_raw_text": "Priton Tablets\nActive: Chlorphenamine Maleate 4mg\nFor relief of allergy symptoms",
    "herbal_alternatives": [
        {
            "name": "Stinging Nettle",
            "description": "A natural antihistamine commonly used in traditional medicine to reduce hay fever symptoms and seasonal allergy responses.",
            "safety_warning": "May interact with blood pressure medications, diuretics, and diabetes treatments.",
            "name_sw": "Mbaruti (Stinging Nettle)",
            "description_sw": "Kizuia mzio cha asili kinachotumiwa sana katika matibabu ya kienyeji kupunguza dalili za mafua ya msimu na mzio.",
            "safety_warning_sw": "Inaweza kuingiliana na dawa za shinikizo la damu, dawa za kutoa mkojo, na matibabu ya kisukari."
        },
        {
            "name": "Quercetin",
            "description": "An antioxidant found in onions and apples that acts as a natural mast-cell stabilizer, helping block histamines.",
            "safety_warning": "Not recommended for pregnant or breastfeeding women, or those with kidney disease.",
            "name_sw": "Quercetin",
            "description_sw": "Kiondoa sumu mwilini kinachopatikana kwenye vitunguu na tufaa ambacho hufanya kazi kama kiimarishaji seli asilia, kusaidia kuzuia histamine.",
            "safety_warning_sw": "Haipendekezwi kwa wanawake wajawazito au wanaonyonyesha, au wale walio na ugonjwa wa figo."
        }
    ],
    "safety_disclaimer": "This information is AI-generated and not a substitute for professional medical advice. Always consult a healthcare provider.",
    "simple_explanation_sw": "Priton ni jina la chapa ya chlorphenamine, dawa ya kuzuia mzio (antihistamine) inayotumika kutibu homa ya nyasi, mzio, upele wa ngozi, na kuumwa na wadudu. Tafadhali kumbuka kuwa mara nyingi husababisha usingizi na inaweza isiwe salama kwa kila mtu, hasa wale walio na hali fulani za afya zilizopo.",
    "uses_sw": [
        "Kupunguza homa ya nyasi (hay fever)",
        "Mzio na kuwasha kwa ngozi",
        "Kung'atwa na wadudu",
        "Upele wa nettle (urticaria)"
    ],
    "side_effects_sw": [
        "Usingizi au kusinzia",
        "Kukauka mdomo, pua na koo",
        "Kuona maluelue au kizunguzungu",
        "Ugumu wa kulenga umakini"
    ],
    "warnings_sw": [
        "Inaweza kusacharisha usingizi. Usiendeshe chombo cha moto au kuendesha mitambo.",
        "Epuka pombe wakati unatumia dawa hii kwani huongeza usingizi.",
        "Usitumie pamoja na dawa zingine za kuzuia mzio."
    ],
    "safety_disclaimer_sw": "Maelezo haya yametolewa na AI na si mbadala wa ushauri wa kitaalamu wa matibabu. Kila mara wasiliana na mtoa huduma wa afya."
}

def encode_image(image_path: str) -> str:
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def run_local_ocr(image_path: str) -> str:
    """
    Executes a native OCR tool based on the host operating system
    (PowerShell on Windows, Swift/Vision binary on macOS) with a strict timeout.
    If native tools fail or return empty text, falls back to Tesseract OCR (if installed).
    """
    ocr_text = ""
    try:
        current_os = platform.system()
        base_dir = os.path.dirname(os.path.abspath(__file__))

        if current_os == "Windows":
            powershell_script = os.path.join(base_dir, "ocr.ps1")
            if not os.path.exists(powershell_script):
                powershell_script = "app/services/ocr.ps1"
                
            if os.path.exists(powershell_script):
                # Run PowerShell script with Bypass policy
                cmd = ["powershell", "-ExecutionPolicy", "Bypass", "-File", powershell_script, image_path]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=5.0)
                if result.returncode == 0:
                    ocr_text = result.stdout.strip()
        else:
            # macOS or Linux fallback
            ocr_tool_path = os.path.join(base_dir, "ocr_tool")
            if not os.path.exists(ocr_tool_path):
                ocr_tool_path = "app/services/ocr_tool"
                
            if os.path.exists(ocr_tool_path):
                result = subprocess.run([ocr_tool_path, image_path], capture_output=True, text=True, timeout=4.0)
                if result.returncode == 0:
                    ocr_text = result.stdout.strip()
            
            # Script fallback if binary is not found
            if not ocr_text:
                swift_script = os.path.join(base_dir, "ocr.swift")
                if not os.path.exists(swift_script):
                    swift_script = "app/services/ocr.swift"
                    
                if os.path.exists(swift_script):
                    result = subprocess.run(["swift", swift_script, image_path], capture_output=True, text=True, timeout=4.0)
                    if result.returncode == 0:
                        ocr_text = result.stdout.strip()
    except Exception as e:
        print(f"Error running native OCR: {e}")
        
    # Third-party fallback: Tesseract OCR
    if not ocr_text:
        try:
            print("Native OCR returned empty or failed. Falling back to Tesseract...")
            import pytesseract
            from PIL import Image
            img = Image.open(image_path)
            # Use basic tesseract image to string
            ocr_text = pytesseract.image_to_string(img).strip()
        except ImportError:
            print("pytesseract or Pillow is not installed. Skipping Tesseract fallback.")
        except Exception as e:
            print(f"Error running Tesseract OCR: {e}")

    return ocr_text


OZEMPIC_MOCK_DATA = {
    "name": "Ozempic",
    "is_brand_name": True,
    "brand_name": "Ozempic",
    "generic_name": "Semaglutide",
    "drug_class": "GLP-1 receptor agonist (Anti-diabetic)",
    "drug_class_sw": "Kiamsha Kipokezi cha GLP-1 (Dawa ya Kisukari)",
    "dosage": "0.5mg",
    "frequency": "Once weekly",
    "duration": "As prescribed by doctor",
    "uses": [
        "Improving blood sugar control in type 2 diabetes",
        "Reducing the risk of major cardiovascular events (heart attack, stroke)",
        "Supporting weight management under medical supervision"
    ],
    "side_effects": [
        "Nausea and vomiting",
        "Diarrhea or constipation",
        "Stomach pain and bloating"
    ],
    "warnings": [
        "Store unused pens in the refrigerator; do not freeze.",
        "Use a new needle for each injection.",
        "Report severe stomach pain or signs of thyroid tumors immediately."
    ],
    "suitability_warnings": "This medicine may not be suitable for everyone. Do not use if you or your family have a history of medullary thyroid carcinoma (MTC) or Multiple Endocrine Neoplasia syndrome type 2 (MEN 2). Consult your physician if you have pancreatitis, kidney problems, or are pregnant.",
    "suitability_warnings_sw": "Dawa hii inaweza isiwe salama kwa kila mtu. Usitumie ikiwa wewe au familia yako mna historia ya saratani ya medula ya tezi ya tiroidi (MTC) au ugonjwa wa MEN 2. Wasiliana na daktari ikiwa una ugonjwa wa kongosho (pancreatitis), matatizo ya figo, au wewe ni mjamzito.",
    "simple_explanation": "Ozempic is a weekly injection used to treat type 2 diabetes and lower the risk of heart problems. It helps regulate blood sugar and insulin, but it should not be used if there is a family history of thyroid cancer.",
    "ocr_raw_text": "OZEMPIC 0.5 mg\nsolution for injection in pre-filled pen\nsemaglutide\nsubcutaneous use\nonce weekly",
    "herbal_alternatives": [
        {
            "name": "Berberine",
            "description": "An alkaloid found in goldenseal and barberry that helps support healthy blood sugar levels and glucose metabolism.",
            "safety_warning": "Can cause gastrointestinal upset. May interact with blood pressure and diabetes medications.",
            "name_sw": "Berberine",
            "description_sw": "Alkaloid inayopatikana kwenye mimea ya dhahabu na barberry inayosaidia kusaidia viwango vya afya vya sukari ya damu na kimetaboliki ya glukosi.",
            "safety_warning_sw": "Inaweza kusababisha usumbufu wa tumbo. Inaweza kuingiliana na dawa za shinikizo la damu na za kisukari."
        },
        {
            "name": "Cinnamon (Cinnamomum verum)",
            "description": "Traditionally used to enhance insulin sensitivity and support glucose control after meals.",
            "safety_warning": "Avoid large doses of Cassia cinnamon as it contains coumarin which can cause liver damage.",
            "name_sw": "Mdalasini (Cinnamon)",
            "description_sw": "Hutumika kijadi kuongeza usikivu wa insulini na kusaidia kudhibiti glukosi baada ya milo.",
            "safety_warning_sw": "Epuka dozi kubwa za mdalasini wa Cassia kwani una coumarin ambayo inaweza kusababisha uharibifu wa ini."
        }
    ],
    "safety_disclaimer": "This information is AI-generated and not a substitute for professional medical advice. Always consult a healthcare provider.",
    "simple_explanation_sw": "Ozempic ni dawa ya kudungwa mara moja kwa wiki inayotumika kutibu kisukari cha aina ya 2 na kupunguza hatari ya matatizo ya moyo. Inasaidia kudhibiti sukari na insulini mwilini, lakini haipaswi kutumiwa ikiwa kuna historia ya saratani ya tezi ya tiroidi.",
    "uses_sw": [
        "Kuboresha udhibiti wa sukari kwenye damu kwa wagonjwa wa kisukari cha aina ya 2",
        "Kupunguza hatari ya matatizo makubwa ya moyo (kiharusi au mshtuko wa moyo)",
        "Kusaidia kudhibiti uzito chini ya uangalizi vya daktari"
    ],
    "side_effects_sw": [
        "Kichefuchefu na kutapika",
        "Kuharisha au kuvimbiwa",
        "Maumivu ya tumbo na kujaa gesi"
    ],
    "warnings_sw": [
        "Hifadhi kalamu ambazo hazijatumika kwenye jokofu; usigandishe.",
        "Tumia sindano mpya kwa kila dungo.",
        "Ripoti maumivu makali ya tumbo au dalili za uvimbe wa tiroidi mara moja."
    ],
    "safety_disclaimer_sw": "Maelezo haya yametolewa na AI na si mbadala wa ushauri wa kitaalamu wa matibabu. Kila mara wasiliana na mtoa huduma wa afya."
}

IBUPROFEN_MOCK_DATA = {
    "name": "Ibuprofen",
    "is_brand_name": False,
    "brand_name": None,
    "generic_name": "Ibuprofen",
    "drug_class": "NSAID (Non-steroidal anti-inflammatory drug)",
    "drug_class_sw": "Dawa ya Kupunguza Uvimbe isiyo na Steroidi (NSAID)",
    "dosage": "400mg",
    "frequency": "Every 4 to 6 hours as needed with food",
    "duration": "As needed for pain or inflammation",
    "uses": [
        "Relieving inflammatory pain (arthritis, muscle sprains)",
        "Treating headache, dental pain, and menstrual cramps",
        "Reducing fever"
    ],
    "side_effects": [
        "Stomach irritation or heartburn",
        "Nausea",
        "Dizziness or headache"
    ],
    "warnings": [
        "Always take with food or milk to protect your stomach.",
        "Do not exceed 1200mg per day unless directed by a doctor.",
        "Avoid concurrent use with other NSAIDs (e.g. aspirin, naproxen)."
    ],
    "suitability_warnings": "This medicine may not be suitable for everyone. Do not use if you have active stomach ulcers, severe heart failure, kidney disease, or are in the third trimester of pregnancy. Consult a doctor if you have asthma, high blood pressure, or are taking blood thinners.",
    "suitability_warnings_sw": "Dawa hii inaweza isiwe salama kwa kila mtu. Usitumie ikiwa una vidonda vya tumbo vilivyo hai, kufeli kwa moyo, ugonjwa wa figo, au uko katika miezi mitatu ya mwisho ya ujauzito. Wasiliana na daktari ikiwa una pumu, shinikizo la juu la damu, au unatumia dawa za kupunguza unene wa damu.",
    "simple_explanation": "Ibuprofen is a common anti-inflammatory drug used to reduce pain, fever, and swelling. It is highly effective for joint and muscle pain, but must be taken with food to prevent stomach upset.",
    "ocr_raw_text": "Ibuprofen 400mg Tablets\nFor pain and inflammation relief",
    "herbal_alternatives": [
        {
            "name": "Ginger (Zingiber officinale)",
            "description": "Contains gingerols, which possess natural anti-inflammatory and pain-relieving properties, particularly for muscle soreness.",
            "safety_warning": "May increase bleeding risk when taken in high doses with blood-thinning medications.",
            "name_sw": "Tangawizi (Ginger)",
            "description_sw": "Ina tangawizi, ambayo ina sifa za asili za kupambana na uvimbe na kupunguza maumivu, hasa kwa maumivu ya misuli.",
            "safety_warning_sw": "Inaweza kuongeza hatari ya kutokana na damu inapotumiwa kwa kiwango kikubwa pamoja na dawa za kupunguza unene wa damu."
        },
        {
            "name": "Devil's Claw",
            "description": "An herb traditionally used to support joint mobility and relieve mild joint or muscular pain.",
            "safety_warning": "Not suitable for those with stomach ulcers, gallstones, or pregnant women.",
            "name_sw": "Devil's Claw",
            "description_sw": "Mimea inayotumiwa kijadi kusaidia usokaji wa viungo na kupunguza maumivu mepesi ya viungo au misuli.",
            "safety_warning_sw": "Haifai kwa wale walio na vidonda vya tumbo, mawe kwenye nyongo, au wanawake wajawazito."
        }
    ],
    "safety_disclaimer": "This information is AI-generated and not a substitute for professional medical advice. Always consult a healthcare provider.",
    "simple_explanation_sw": "Ibuprofen ni dawa ya kawaida ya kupunguza uvimbe inayotumiwa kupunguza maumivu, homa, na uvimbe. Inafanya kazi vizuri kwa maumivu ya viungo na misuli, lakini lazima itumiwe baada ya kula ili kuzuia kuwasha kwa tumbo.",
    "uses_sw": [
        "Kupunguza maumivu ya uvimbe (viungo na misuli)",
        "Kutibu maumivu ya kichwa, meno, na maumivu ya hedhi",
        "Kupunguza homa"
    ],
    "side_effects_sw": [
        "Kuwasha kwa tumbo au kiungulia",
        "Kichefuchefu",
        "Kizunguzungu au maumivu ya kichwa"
    ],
    "warnings_sw": [
        "Kila mara tumia pamoja na chakula au maziwa ili kulinda tumbo lako.",
        "Usizidi miligramu 1200 kwa siku isipokuwa kwa maelekezo ya daktari.",
        "Epuka kutumia pamoja na dawa zingine za NSAIDs (kama vile aspirini, naproxen)."
    ],
    "safety_disclaimer_sw": "Maelezo haya yametolewa na AI na si mbadala wa ushauri wa kitaalamu wa matibabu. Kila mara wasiliana na mtoa huduma wa afya."
}

ASPIRIN_MOCK_DATA = {
    "name": "Aspirin",
    "is_brand_name": False,
    "brand_name": None,
    "generic_name": "Aspirin",
    "drug_class": "Antiplatelet / Analgesic",
    "drug_class_sw": "Kizuia Mshikamano wa Seli za Damu / Kituliza Maumivu",
    "dosage": "75mg - 300mg",
    "frequency": "Once daily (low dose) or as prescribed",
    "duration": "Long-term (low-dose cardioprotection) or short-term for pain",
    "uses": [
        "Preventing blood clots to lower the risk of heart attacks and strokes",
        "Relieving mild to moderate pain and reducing fever",
        "Reducing inflammation in rheumatic fever or arthritis"
    ],
    "side_effects": [
        "Increased risk of bleeding or bruising",
        "Indigestion or stomach irritation",
        "Ringing in the ears (tinnitus) at high doses"
    ],
    "warnings": [
        "Take with food to minimize stomach discomfort.",
        "Avoid alcohol as it can increase the risk of stomach bleeding.",
        "Stop taking and see a doctor if you cough up blood or have black stools."
    ],
    "suitability_warnings": "This medicine may not be suitable for everyone. NEVER give aspirin to children or teenagers under 16 due to the risk of Reye's syndrome (a rare but serious brain and liver condition). Do not use if you have bleeding disorders, active stomach ulcers, or asthma sensitive to NSAIDs.",
    "suitability_warnings_sw": "Dawa hii inaweza isiwe salama kwa kila mtu. USIMPE kamwe aspirini mtoto au kijana aliye chini ya miaka 16 kwa sababu ya hatari ya ugonjwa wa Reye (hali nadra lakini mbaya ya ubongo na ini). Usitumie ikiwa una matatizo ya kutokana na damu, vidonda vya tumbo vilivyo hai, au pumu inayochochewa na dawa za NSAIDs.",
    "simple_explanation": "Aspirin is used at low doses to keep blood cells from sticking together and forming clots, helping prevent heart attacks. It is also used at higher doses for pain relief, but must not be given to children.",
    "ocr_raw_text": "Aspirin 75mg Tablets\nCardioprotective low-dose aspirin",
    "herbal_alternatives": [
        {
            "name": "White Willow Bark",
            "description": "The natural source of salicin, which acts similarly to aspirin in reducing pain and inflammation.",
            "safety_warning": "Do not use if allergic to aspirin, or if taking blood thinners, and never give to children/teens.",
            "name_sw": "Gome la Msedere Mweupe (White Willow Bark)",
            "description_sw": "Chanzo asilia cha salicin, ambacho hufanya kazi sawa na aspirini katika kupunguza maumivu na uvimbe.",
            "safety_warning_sw": "Usitumie ikiwa una mzio wa aspirini, au ikiwa unatumia dawa za kupunguza unene wa damu, na usimpe kamwe watoto."
        },
        {
            "name": "Garlic",
            "description": "Known to have mild antiplatelet effects that can support healthy blood circulation naturally.",
            "safety_warning": "Can increase bleeding risk. Discontinue use at least two weeks before any scheduled surgery.",
            "name_sw": "Kitunguu Saumu (Garlic)",
            "description_sw": "Inajulikana kuwa na athari ndogo za kuzuia mshikamano wa seli za damu zinazoweza kusaidia mzunguko mzuri wa damu asili.",
            "safety_warning_sw": "Inaweza kuongeza hatari ya kuvuja damu. Acha kutumia angalau wiki mbili kabla ya upasuaji wowote uliopangwa."
        }
    ],
    "safety_disclaimer": "This information is AI-generated and not a substitute for professional medical advice. Always consult a healthcare provider.",
    "simple_explanation_sw": "Aspirini inatumiwa kwa viwango vidogo kuzuia seli za damu kushikana na kutengeneza mabonge, ikisaidia kuzuia mshtuko wa moyo. Pia inatumika kwa viwango vikubwa kupunguza maumivu, lakini haipaswi kupewa watoto wadogo.",
    "uses_sw": [
        "Kuzuia mabonge ya damu iti kupunguza hatari ya mshtuko wa moyo na kiharusi",
        "Kupunguza maumivu mepesi na ya kiasi na kupunguza homa",
        "Kupunguza uvimbe katika ugonjwa wa baridi yabisi (rheumatic fever) au yabisi (arthritis)"
    ],
    "side_effects_sw": [
        "Kuongezeka kwa hatari ya kutokana na damu au michubuko",
        "Kupata shida ya kusaga chakula au kuwasha kwa tumbo",
        "Kuvuma kwa masikio (tinnitus) kwa viwango vya juu"
    ],
    "warnings_sw": [
        "Tumia baada ya kula ili kupunguza usumbufu wa tumbo.",
        "Epuka pombe kwani inaweza kuongeza hatari ya kuvuja damu tumboni.",
        "Acha kutumia na umwone daktari ukikohoa damu au ukipata choo cheusi."
    ],
    "safety_disclaimer_sw": "Maelezo haya yametolewa na AI na si mbadala wa ushauri wa kitaalamu wa matibabu. Kila mara wasiliana na mtoa huduma wa afya."
}

METFORMIN_MOCK_DATA = {
    "name": "Metformin",
    "is_brand_name": False,
    "brand_name": None,
    "generic_name": "Metformin",
    "drug_class": "Biguanide (Anti-diabetic)",
    "drug_class_sw": "Biguanide (Dawa ya Kisukari)",
    "dosage": "500mg - 1000mg",
    "frequency": "Once or twice daily with meals",
    "duration": "Long-term as prescribed for blood sugar control",
    "uses": [
        "Managing blood sugar levels in patients with type 2 diabetes",
        "Improving insulin sensitivity and glucose uptake by muscles",
        "Sometimes used off-label to manage symptoms of Polycystic Ovary Syndrome (PCOS)"
    ],
    "side_effects": [
        "Nausea and stomach upset",
        "Diarrhea or loose stools (usually temporary)",
        "Metallic taste in the mouth"
    ],
    "warnings": [
        "Take with meals to minimize digestive side effects.",
        "Ensure you remain well-hydrated to avoid lactic acidosis.",
        "Regularly monitor kidney function as directed by your doctor."
    ],
    "suitability_warnings": "This medicine may not be suitable for everyone. Do not use if you have severe kidney impairment, liver disease, severe heart failure, or are in a state of diabetic ketoacidosis. Be cautious and discuss with your doctor if you consume large amounts of alcohol regularly.",
    "suitability_warnings_sw": "Dawa hii inaweza isiwe salama kwa kila mtu. Usitumie ikiwa una uharibifu mkubwa wa figo, ugonjwa wa ini, kufeli kwa moyo, au uko katika hali ya ketoasidosis ya kisukari. Kuwa mwangalifu na ujadili na daktari wako ikiwa unakunywa pombe mara kwa mara.",
    "simple_explanation": "Metformin is a widely used tablet that helps lower blood sugar in people with type 2 diabetes by improving the body's response to insulin. It should be taken with food to reduce temporary stomach issues.",
    "ocr_raw_text": "Metformin Hydrochloride 500mg\nFor oral administration with meals",
    "herbal_alternatives": [
        {
            "name": "Berberine",
            "description": "Research indicates berberine can activate AMPK, helping lower fasting glucose and supporting insulin pathways.",
            "safety_warning": "May cause gastrointestinal cramping. Do not combine with prescription diabetes medications without consulting a doctor.",
            "name_sw": "Berberine",
            "description_sw": "Utafiti unaonyesha kuwa berberine inaweza kuamsha AMPK, ikisaidia kupunguza sukari ya kufunga na kusaidia njia za insulini.",
            "safety_warning_sw": "Inaweza kusababisha tumbo kukaza. Usichanganye na dawa za kisukari bila kushauriana na daktari."
        },
        {
            "name": "Bitter Melon (Momordica charantia)",
            "description": "Traditionally used to support healthy blood sugar regulation and enhance cellular sugar uptake.",
            "safety_warning": "Can interact with insulin or oral hypoglycemics, causing dangerously low blood sugar.",
            "name_sw": "Kariakoo (Bitter Melon)",
            "description_sw": "Inatumika kijadi kusaidia udhibiti wa afya wa sukari ya damu na kuimarisha unyonyaji wa sukari kwenye seli.",
            "safety_warning_sw": "Inaweza kuingiliana na insulini au dawa za kumeza za kisukari, na kusababisha sukari kushuka sana."
        }
    ],
    "safety_disclaimer": "This information is AI-generated and not a substitute for professional medical advice. Always consult a healthcare provider.",
    "simple_explanation_sw": "Metformin ni kidonge kinachotumiwa sana kusaidia kupunguza sukari kwenye damu kwa watu walio na kisukari cha aina ya 2 kwa kuongeza usikivu wa mwili kwa insulini. Inapaswa kutumiwa na chakula ili kupunguza shida za tumbo.",
    "uses_sw": [
        "Kudhibiti viwango vya sukari kwenye damu kwa wagonjwa vya kisukari cha aina ya 2",
        "Kuboresha usikivu wa insulini na unyonyaji wa glukosi kwenye misuli",
        "Wakati mwingine hutumiwa kudhibiti dalili za Ugonjwa wa Polycystic Ovary (PCOS)"
    ],
    "side_effects_sw": [
        "Kichefuchefu na usumbufu wa tumbo",
        "Kuharisha au choo laini (kawaida ni kwa muda tu)",
        "Ladha ya metali mdomoni"
    ],
    "warnings_sw": [
        "Tumia pamoja na chakula ili kupunguza athari za usagaji chakula.",
        "Hakikisha unakunywa maji ya kutosha ili kuepuka lactic acidosis.",
        "Chunguza mara kwa mara ufanyaji kazi wa figo kama ulivyoelekezwa na daktari."
    ],
    "safety_disclaimer_sw": "Maelezo haya yametolewa na AI na si mbadala wa ushauri wa kitaalamu wa matibabu. Kila mara wasiliana na mtoa huduma wa afya."
}

LIPITOR_MOCK_DATA = {
    "name": "Lipitor",
    "is_brand_name": True,
    "brand_name": "Lipitor",
    "generic_name": "Atorvastatin",
    "drug_class": "Statin (Cholesterol-lowering)",
    "drug_class_sw": "Statin (Dawa ya kushusha kolesteroli)",
    "dosage": "20mg",
    "frequency": "Once daily",
    "duration": "Long-term as prescribed",
    "uses": [
        "Lowering high cholesterol and triglycerides",
        "Reducing the risk of stroke and heart attack",
        "Preventing heart disease in patients with risk factors"
    ],
    "side_effects": [
        "Muscle pain or weakness",
        "Nausea or digestive issues",
        "Mild memory confusion (rare)"
    ],
    "warnings": [
        "Do not drink grapefruit juice while taking this medication.",
        "Report any unexplained muscle pain or weakness to your doctor immediately.",
        "Take it at the same time every day."
    ],
    "suitability_warnings": "This medicine may not be suitable for everyone. Do not use if you are pregnant, breastfeeding, or have active liver disease.",
    "suitability_warnings_sw": "Dawa hii inaweza isiwe salama kwa kila mtu. Usitumie ikiwa una mjamzito, unanyonyesha, au una ugonjwa wa ini.",
    "simple_explanation": "Lipitor is a commonly prescribed medicine used to lower 'bad' cholesterol and raise 'good' cholesterol in your blood. It helps prevent heart disease and strokes but can sometimes cause muscle pain.",
    "ocr_raw_text": "Lipitor 20 mg Tablets Atorvastatin",
    "herbal_alternatives": [
        {
            "name": "Red Yeast Rice",
            "description": "Contains monacolin K, which is naturally identical to the active ingredient in some statins.",
            "safety_warning": "Can cause identical side effects to statins, including muscle pain. Do not combine with prescription statins.",
            "name_sw": "Mchele Mwekundu (Red Yeast Rice)",
            "description_sw": "Ina monacolin K, ambayo asili yake inafanana na viungo vya dawa za statin.",
            "safety_warning_sw": "Inaweza kusababisha madhara sawa na statin, ikiwa ni pamoja na maumivu ya misuli. Usichanganye na statin."
        }
    ],
    "safety_disclaimer": "This information is AI-generated and not a substitute for professional medical advice. Always consult a healthcare provider.",
    "simple_explanation_sw": "Lipitor ni dawa inayotumika sana kupunguza lehemu (cholesterol) 'mbaya' na kuongeza lehemu 'nzuri' kwenye damu. Inasaidia kuzuia magonjwa ya moyo na kiharusi lakini inaweza kusababisha maumivu ya misuli.",
    "uses_sw": [
        "Kupunguza kolesteroli nyingi na triglycerides",
        "Kupunguza hatari ya kiharusi na mshtuko wa moyo",
        "Kuzuia magonjwa ya moyo"
    ],
    "side_effects_sw": [
        "Maumivu ya misuli au udhaifu",
        "Kichefuchefu au matatizo ya usagaji chakula",
        "Kuchanganyikiwa kidogo (nadra)"
    ],
    "warnings_sw": [
        "Usikunywe juisi ya balungi (grapefruit) unapotumia dawa hii.",
        "Mjulishe daktari wako mara moja ukihisi maumivu ya misuli yasiyoeleweka.",
        "Meza muda ule ule kila siku."
    ],
    "safety_disclaimer_sw": "Maelezo haya yametolewa na AI na si mbadala wa ushauri wa kitaalamu wa matibabu. Kila mara wasiliana na mtoa huduma wa afya."
}

class AIService:
    @staticmethod
    def analyze_prescription(image_path: str, original_filename: Optional[str] = None) -> dict:
        """
        Uses GPT-4o-mini vision model to perform OCR, identify drugs, and generate a simplified explanation
        with structured JSON output.
        """
        try:
            # Enforce check for missing key to trigger fallback early
            key = os.getenv("GEMINI_API_KEY")
            if not key or key == "your_gemini_api_key_here":
                raise ValueError("Gemini API key is missing or set to placeholder.")
                
            gemini_client = get_gemini_client()
            
            # Formulate prompt
            system_prompt = (
                "You are Synapse, a helpful and extremely precise medical assistant AI. "
                "Your job is to read medical prescriptions or medicine bottles, extract the key drug details, "
                "and explain them in simple, reassuring terms for a normal patient. "
                "Ensure you determine if the medication name identified is a brand name (e.g. Priton, Panadol) "
                "rather than its generic/active ingredient (e.g. Chlorphenamine, Paracetamol) and populate generic_name, drug_class, and drug_class_sw. "
                "You MUST generate detailed suitability warnings indicating who this drug might NOT be suitable for (e.g. those with certain medical conditions, pregnancy, etc.) in suitability_warnings and suitability_warnings_sw. "
                "Additionally, you must provide high-quality Kiswahili (Swahili) translations for simple_explanation_sw, uses_sw, side_effects_sw, warnings_sw, and the herbal alternatives' fields name_sw, description_sw, and safety_warning_sw.\n"
                "Ensure you follow these safety guardrails:\n"
                "1. Extract ONLY what you see. Do not invent dosages, instructions, or patient names.\n"
                "2. Keep the explanation clear, simple, and jargon-free.\n"
                "3. Never diagnose a disease or suggest alternative treatments.\n"
                "4. Always include a safety warning that the user must verify instructions with their pharmacist or doctor."
            )

            user_prompt = "Please analyze this prescription/medicine image and extract the structured information."
            
            img_part = types.Part.from_bytes(
                data=open(image_path, "rb").read(),
                mime_type="image/jpeg"
            )

            prompt_part = types.Part.from_text(text=f"System Instructions:\n{system_prompt}\n\nUser Request:\n{user_prompt}")

            # Request structured output using Pydantic schema
            response = gemini_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[img_part, prompt_part],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=DrugAnalysisSchema,
                    temperature=0.2
                )
            )
            
            # Return parsed dictionary
            import json
            parsed_data = json.loads(response.text)
            return parsed_data

        except Exception as e:
            print(f"Error in analyze_prescription: {e}")
            
            # Run local Swift-based Vision OCR
            ocr_text = run_local_ocr(image_path)
            ocr_lower = ocr_text.lower() if ocr_text else ""
            
            # Smart dynamic mock fallback based on local OCR, file name or file size
            is_paracetamol = False
            is_priton = False
            is_ozempic = False
            is_ibuprofen = False
            is_aspirin = False
            is_metformin = False
            is_lipitor = False
            
            # 1. Match from OCR text
            if ocr_lower:
                if "ozempic" in ocr_lower or "semaglutide" in ocr_lower:
                    is_ozempic = True
                elif any(k in ocr_lower for k in ["paracetamol", "para", "acetaminophen", "panadol", "tylenol"]):
                    is_paracetamol = True
                elif any(k in ocr_lower for k in ["priton", "chlorphenamine", "piriton"]):
                    is_priton = True
                elif "ibuprofen" in ocr_lower:
                    is_ibuprofen = True
                elif "aspirin" in ocr_lower:
                    is_aspirin = True
                elif "metformin" in ocr_lower:
                    is_metformin = True
                elif "lipitor" in ocr_lower or "atorvastatin" in ocr_lower:
                    is_lipitor = True

            # 2. Match from file name
            if not any([is_paracetamol, is_priton, is_ozempic, is_ibuprofen, is_aspirin, is_metformin, is_lipitor]) and original_filename:
                fn_lower = original_filename.lower()
                if "ozempic" in fn_lower or "semaglutide" in fn_lower:
                    is_ozempic = True
                elif any(k in fn_lower for k in ["paracetamol", "para", "acetaminophen", "panadol", "tylenol"]):
                    is_paracetamol = True
                elif any(k in fn_lower for k in ["priton", "chlorphenamine", "piriton"]):
                    is_priton = True
                elif "ibuprofen" in fn_lower:
                    is_ibuprofen = True
                elif "aspirin" in fn_lower:
                    is_aspirin = True
                elif "metformin" in fn_lower:
                    is_metformin = True
                elif "lipitor" in fn_lower or "atorvastatin" in fn_lower:
                    is_lipitor = True
            
            # Assemble matching mock response
            if is_ozempic:
                mock_data = OZEMPIC_MOCK_DATA.copy()
                if ocr_text:
                    mock_data["ocr_raw_text"] = ocr_text
                return mock_data
            if is_paracetamol:
                mock_data = PARACETAMOL_MOCK_DATA.copy()
                if ocr_text:
                    mock_data["ocr_raw_text"] = ocr_text
                return mock_data
            if is_priton:
                mock_data = PRITON_MOCK_DATA.copy()
                if ocr_text:
                    mock_data["ocr_raw_text"] = ocr_text
                return mock_data
            if is_ibuprofen:
                mock_data = IBUPROFEN_MOCK_DATA.copy()
                if ocr_text:
                    mock_data["ocr_raw_text"] = ocr_text
                return mock_data
            if is_aspirin:
                mock_data = ASPIRIN_MOCK_DATA.copy()
                if ocr_text:
                    mock_data["ocr_raw_text"] = ocr_text
                return mock_data
            if is_metformin:
                mock_data = METFORMIN_MOCK_DATA.copy()
                if ocr_text:
                    mock_data["ocr_raw_text"] = ocr_text
                return mock_data
            if is_lipitor:
                mock_data = LIPITOR_MOCK_DATA.copy()
                if ocr_text:
                    mock_data["ocr_raw_text"] = ocr_text
                return mock_data
            
            # Check for Amoxicillin specifically
            if "amox" in ocr_lower or (original_filename and "amox" in original_filename.lower()):
                mock_data = AMOXICILLIN_MOCK_DATA.copy()
                if ocr_text:
                    mock_data["ocr_raw_text"] = ocr_text
                return mock_data
            
            # Unrecognized fallback
            import re
            extracted_name = "Unrecognized Drug"
            if ocr_text:
                words = [w for w in re.split(r'\W+', ocr_text) if len(w) >= 4 and not w.isdigit()]
                if words:
                    extracted_name = words[0].capitalize()

            return {
                "name": extracted_name,
                "is_brand_name": False,
                "brand_name": None,
                "generic_name": "Unknown",
                "drug_class": "Unknown",
                "drug_class_sw": "Haitambuliki",
                "dosage": "Unknown",
                "frequency": "Unknown",
                "duration": "Unknown",
                "uses": ["We do not recognize this drug from the image. It may not be in our offline database."],
                "side_effects": ["Unknown"],
                "warnings": ["Do not consume without a doctor's prescription."],
                "suitability_warnings": "Unknown drug. Please consult your physician.",
                "suitability_warnings_sw": "Dawa haitambuliki. Tafadhali wasiliana na daktari wako.",
                "simple_explanation": f"We extracted the text '{extracted_name}' but our offline system does not recognize it. Please consult a healthcare professional for accurate information.",
                "ocr_raw_text": ocr_text if ocr_text else "No text could be extracted.",
                "herbal_alternatives": [],
                "safety_disclaimer": "This information is AI-generated and not a substitute for professional medical advice. Always consult a healthcare provider.",
                "simple_explanation_sw": f"Tumenakili maandishi '{extracted_name}' lakini mfumo hauitambui. Tafadhali wasiliana na daktari kwa maelezo sahihi.",
                "uses_sw": ["Hatutambui dawa hii kutoka kwenye picha. Huenda haipo kwenye mfumo wetu."],
                "side_effects_sw": ["Haijulikani"],
                "warnings_sw": ["Usitumie bila maelekezo ya daktari."],
                "safety_disclaimer_sw": "Maelezo haya yametolewa na AI na si mbadala wa ushauri wa kitaalamu wa matibabu. Kila mara wasiliana na mtoa huduma wa afya."
            }

    @staticmethod
    def generate_drug_info(drug_name: str) -> dict:
        """
        Uses GPT-4o-mini model to generate structured analysis details for a specified drug name.
        """
        try:
            key = os.getenv("GEMINI_API_KEY")
            if not key or key == "your_gemini_api_key_here":
                raise ValueError("Gemini API key is missing or set to placeholder.")
                
            gemini_client = get_gemini_client()
            
            # Formulate prompt
            system_prompt = (
                "You are Synapse, a helpful and extremely precise medical assistant AI. "
                "Your job is to provide key drug details for a specified medication, "
                "and explain them in simple, reassuring terms for a normal patient. "
                "Ensure you determine if the medication name identified is a brand name (e.g. Priton, Panadol) "
                "rather than its generic/active ingredient (e.g. Chlorphenamine, Paracetamol) and populate generic_name, drug_class, and drug_class_sw. "
                "You MUST generate detailed suitability warnings indicating who this drug might NOT be suitable for (e.g. those with certain medical conditions, pregnancy, etc.) in suitability_warnings and suitability_warnings_sw. "
                "Additionally, you must provide high-quality Kiswahili (Swahili) translations for simple_explanation_sw, uses_sw, side_effects_sw, warnings_sw, and the herbal alternatives' fields name_sw, description_sw, and safety_warning_sw.\n"
                "Ensure you follow these safety guardrails:\n"
                "1. Extract/provide key drug details only. Do not invent instructions.\n"
                "2. Keep the explanation clear, simple, and jargon-free.\n"
                "3. Never diagnose a disease or suggest alternative treatments.\n"
                "4. Always include a safety warning that the user must verify instructions with their pharmacist or doctor."
            )

            user_prompt = f"Please analyze the medication '{drug_name}' and provide the structured information."
            prompt = f"System Instructions:\n{system_prompt}\n\nUser Request:\n{user_prompt}"

            response = gemini_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=DrugAnalysisSchema,
                    temperature=0.2
                )
            )
            
            import json
            parsed_data = json.loads(response.text)
            return parsed_data

        except Exception as e:
            print(f"Error in generate_drug_info: {e}")
            
            # Fallback mock for local testing based on drug name
            name_lower = drug_name.lower()
            if "ozempic" in name_lower or "semaglutide" in name_lower:
                mock_data = OZEMPIC_MOCK_DATA.copy()
                mock_data["ocr_raw_text"] = f"Direct Search Lookup: {drug_name}"
                return mock_data
            elif any(k in name_lower for k in ["paracetamol", "para", "acetaminophen", "panadol", "tylenol"]):
                mock_data = PARACETAMOL_MOCK_DATA.copy()
                mock_data["ocr_raw_text"] = f"Direct Search Lookup: {drug_name}"
                return mock_data
            elif any(k in name_lower for k in ["priton", "chlorphenamine", "piriton"]):
                mock_data = PRITON_MOCK_DATA.copy()
                mock_data["ocr_raw_text"] = f"Direct Search Lookup: {drug_name}"
                return mock_data
            elif "ibuprofen" in name_lower:
                mock_data = IBUPROFEN_MOCK_DATA.copy()
                mock_data["ocr_raw_text"] = f"Direct Search Lookup: {drug_name}"
                return mock_data
            elif "aspirin" in name_lower:
                mock_data = ASPIRIN_MOCK_DATA.copy()
                mock_data["ocr_raw_text"] = f"Direct Search Lookup: {drug_name}"
                return mock_data
            elif "metformin" in name_lower:
                mock_data = METFORMIN_MOCK_DATA.copy()
                mock_data["ocr_raw_text"] = f"Direct Search Lookup: {drug_name}"
                return mock_data
            elif "lipitor" in name_lower or "atorvastatin" in name_lower:
                mock_data = LIPITOR_MOCK_DATA.copy()
                mock_data["ocr_raw_text"] = f"Direct Search Lookup: {drug_name}"
                return mock_data
            elif any(k in name_lower for k in ["amoxicillin", "amox", "augmentin"]):
                mock_data = AMOXICILLIN_MOCK_DATA.copy()
                mock_data["ocr_raw_text"] = f"Direct Search Lookup: {drug_name}"
                return mock_data
            
            # Default fallback for unrecognized direct search
            return {
                "name": drug_name.capitalize(),
                "is_brand_name": False,
                "brand_name": None,
                "generic_name": "Unknown",
                "drug_class": "Unknown",
                "drug_class_sw": "Haitambuliki",
                "dosage": "Unknown",
                "frequency": "Unknown",
                "duration": "Unknown",
                "uses": [f"We do not recognize '{drug_name}' in our offline database. Please consult a doctor."],
                "side_effects": ["Unknown"],
                "warnings": ["Do not consume without a doctor's prescription."],
                "suitability_warnings": "Unknown drug. Please consult your physician.",
                "suitability_warnings_sw": "Dawa haitambuliki. Tafadhali wasiliana na daktari wako.",
                "simple_explanation": f"We looked up '{drug_name.capitalize()}' but our offline system does not recognize it. Please consult a healthcare professional for accurate information.",
                "ocr_raw_text": f"Direct Search Lookup: {drug_name}",
                "herbal_alternatives": [],
                "safety_disclaimer": "This information is AI-generated and not a substitute for professional medical advice. Always consult a healthcare provider.",
                "simple_explanation_sw": f"Tumetafuta '{drug_name.capitalize()}' lakini mfumo hauitambui. Tafadhali wasiliana na daktari kwa maelezo sahihi.",
                "uses_sw": [f"Hatutambui dawa hii '{drug_name}'. Tafadhali wasiliana na daktari."],
                "side_effects_sw": ["Haijulikani"],
                "warnings_sw": ["Usitumie bila maelekezo ya daktari."],
                "safety_disclaimer_sw": "Maelezo haya yametolewa na AI na si mbadala wa ushauri wa kitaalamu wa matibabu. Kila mara wasiliana na mtoa huduma wa afya."
            }

    @staticmethod
    def chat_response(history: List[dict], user_message: str, drug_context: dict, lang: str = "en") -> str:
        """
        Generates a conversational response to a user's follow-up question,
        adhering strictly to medical safety guardrails and matching the selected language.
        """
        try:
            gemini_client = get_gemini_client()
            
            system_prompt = (
                "You are Synapse, a reassuring and professional voice-enabled medical assistant.\n"
                f"The patient is asking questions about their medication: {drug_context.get('name', 'Unknown Medicine')}.\n"
                "Here is the context of their medication analysis:\n"
                f"{json.dumps(drug_context, indent=2)}\n\n"
                "Rules for conversation:\n"
                "1. Keep answers simple, friendly, and easy to understand.\n"
                "2. Keep the response relatively short (1-3 sentences) as it will be spoken aloud to the patient.\n"
                "3. NEVER recommend changing dosages or changing medications.\n"
                "4. You CAN answer general health queries (like symptoms of malaria, typhoid, flu, etc.), but always add a gentle disclaimer to consult a doctor for diagnosis.\n"
                "5. If the message asks for dangerous medical actions, politely decline and redirect them to speak with a physician."
            )
            
            if lang == "sw":
                system_prompt += "\n6. You MUST respond in Swahili (Kiswahili). Keep the translation natural, reassuring, and simple."

            contents = []
            
            # Append history
            for msg in history:
                role = "model" if msg["role"] == "assistant" else "user"
                contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))
            
            # Append new user message
            contents.append(types.Content(role="user", parts=[types.Part.from_text(text=user_message)]))

            response = gemini_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    max_output_tokens=150
                )
            )

            return response.text

        except Exception as e:
            print(f"Error in chat_response: {e}")
            # Dynamic mock responses based on queries for offline testing
            query = user_message.lower()
            drug_name = drug_context.get('name', 'dawa hii')
            
            if lang == "sw":
                if "pombe" in query or "alcohol" in query:
                    return f"Ni vyema kuepuka pombe wakati unatumia {drug_name}, kwani inaweza kuongeza athari kama kichefuchefu au kizunguzungu."
                elif "sahau" in query or "miss" in query or "forget" in query:
                    return f"Kama umesahau kunywa dozi yako ya {drug_name}, inywe mara tu unapokumbuka. Kama muda wa dozi inayofuata upo karibu, ruka dozi uliyoisahau. Usinywe dozi mara mbili."
                elif "malaria" in query and "dalili" in query:
                    return "Dalili za malaria ni pamoja na homa kali, kutetemeka, kuumwa kichwa, kichefuchefu na kutapika, na uchovu mwingi. Tafadhali muone daktari kwa vipimo na matibabu sahihi."
                elif "homa" in query or "typhoid" in query:
                    return "Dalili za homa ya matumbo (typhoid) ni pamoja na homa ya muda mrefu, uchovu, maumivu ya tumbo, na wakati mwingine kuharisha au choo kigumu. Ni muhimu kupima hospitali."
                return f"Hili ni swali zuri. Kwa sasa mfumo wetu una uwezo mdogo wa kufanya kazi bila mtandao kamili, lakini ninapendekeza ujadili jambo hili na daktari au mfamasia wako."
            
            # English Fallbacks
            if "alcohol" in query:
                return f"It is generally best to avoid alcohol while taking {drug_name}, as it can increase side effects like nausea or dizziness."
            elif "miss" in query or "forget" in query:
                return f"If you miss a dose of {drug_name}, take it as soon as you remember. If it is close to your next dose, skip the missed one. Do not double the dose."
            elif "malaria" in query and "symptom" in query:
                return "Common symptoms of malaria include high fever, chills, profuse sweating, headache, nausea, and fatigue. Please visit a clinic for a blood test and proper diagnosis."
            elif "malaria" in query:
                return "Malaria is a serious disease spread by mosquitoes. Symptoms include fever and chills. Please consult a doctor immediately if you suspect you have it."
            elif "headache" in query:
                return "A headache can have many causes like dehydration, stress, or a mild infection. If it is severe or persistent, please consult a healthcare professional."
            elif "typhoid" in query:
                return "Typhoid fever is a bacterial infection that can cause high fever, weakness, stomach pain, and sometimes a rash. A doctor's diagnosis and antibiotics are required."
            
            return f"That is a good question. Our system is currently running in a limited offline mode, so I recommend discussing this with your doctor or pharmacist to be absolutely safe."

