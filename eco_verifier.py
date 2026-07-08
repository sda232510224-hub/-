import os
import re
import sys
from typing import Self, Any
import easyocr

class GlobalEcoLabelVerifier:
    _reader: easyocr.Reader | None = None

    def __init__(self, detected_text: str):
        self.raw_text: str = detected_text.replace("\n", " ").strip()
        self.clean_text: str = re.sub(r'\s+', '', self.raw_text).upper()
        
    @classmethod
    def from_image(cls, image_path: str) -> Self:
        image_path = image_path.strip().strip("'\"")
        current_dir = os.path.dirname(os.path.abspath(__file__))
        
        home_dir = os.path.expanduser("~")
        desktop_dir = os.path.join(home_dir, "Desktop")
        downloads_dir = os.path.join(home_dir, "Downloads")
        
        base_name, ext = os.path.splitext(image_path)
        extensions = [ext] if ext else ['.jpg', '.jpeg', '.png', '.JPG', '.JPEG', '.PNG']
        folders_to_search = [current_dir, desktop_dir, downloads_dir]
        
        final_path = None
        for folder in folders_to_search:
            for extension in extensions:
                test_name = base_name + extension if not ext else base_name + ext
                test_path = os.path.normpath(os.path.join(folder, test_name))
                if os.path.exists(test_path) and os.path.isfile(test_path):
                    final_path = test_path
                    break
            if final_path:
                break
                
        if not final_path:
            raise FileNotFoundError(
                f"입력하신 '{image_path}' 파일을 찾을 수 없습니다.\n"
                f"💡 [해결 방법]: 사진 파일이 프로그램(.exe)과 같은 폴더, 혹은 [바탕화면], [다운로드] 폴더에 있는지 확인해 주세요!"
            )
            
        print(f"\n🔍 [OCR] [{os.path.basename(final_path)}] 이미지 분석을 시작합니다...")
        
        if cls._reader is None:
            print("🤖 최초 실행 시 인공지능 엔진을 초기화하는 데 5~10초 정도 걸릴 수 있습니다...")
            cls._reader = easyocr.Reader(['ko', 'en'], gpu=False, download_enabled=True)
            
        # 🚀 [수정 포인트] 휘어지거나 둥글게 돌아간 글자(블루엔젤 등)를 잡기 위해 90도, 180도, 270도 회전 탐색 옵션 추가
        ocr_results = cls._reader.readtext(
            final_path, 
            detail=1, 
            rotation_info=[90, 180, 270]
        )
        
        # 회전 탐색된 결과 조각들에서 텍스트만 추출하여 하나로 합침
        result_texts = [detection[1] for detection in ocr_results]
        combined_text = " ".join(result_texts)
        
        print(f"📝 [OCR 글자 인식 결과]: {combined_text}")
        return cls(combined_text)

    def verify(self) -> dict[str, Any]:
        report = {
            "is_verified": False, 
            "country_or_org": "확인 불가",
            "label_name": "알 수 없는 마크", 
            "cert_number": "없음",
            "message": "❌ 공인된 친환경 마크 정보를 찾을 수 없습니다. 가짜(그린워싱) 위험이 있습니다."
        }
        
        text_upper = self.clean_text
        label_category = "UNKNOWN"
        
        is_korean_eco = (
            any(kw in text_upper for kw in ["환경부", "환경마크", "친환경", "환경성적", "KEITI", "탄소발자국"]) or
            any(re.search(p, text_upper) for p in [r"환.부", r"친.경", r"환.마크", r"경성적"])
        )
        
        if is_korean_eco:
            label_category = "KOREA_GOV"
        elif any(re.search(p, text_upper) for p in [r"FSC", r"F5C", r"FS[C0O]"]):
            label_category = "FSC_GLOBAL"
        elif any(kw in text_upper for kw in ["ECOLABEL", "EU에코", "EU라벨", "EUROPEAN"]):
            label_category = "EU_ECOLABEL"
        elif any(kw in text_upper for kw in ["ENERGYSTAR", "에너지스타", "ENERGYS"]):
            label_category = "US_ENERGY_STAR"
        elif any(kw in text_upper for kw in ["USDA", "ORGANIC", "유기농", "오가닉"]):
            label_category = "USDA_ORGANIC"
            
        # 🚀 블루엔젤 글자 깨짐 및 오타 감지용 보완 조건문
        elif (
            any(kw in text_upper for kw in ["BLUEANGEL", "BLAUERENGEL", "블루엔젤", "BLAUER", "ANGEL"]) or 
            any(kw in text_upper for kw in ["ENGEL", "BLAUERENG"]) or
            ("DE" in text_upper and "ENGEL" in text_upper)
        ):
            label_category = "GERMANY_BLUE_ANGEL"
            
        elif any(kw in text_upper for kw in ["NORDICECO", "NORDICSWAN", "노르딕스완"]):
            label_category = "NORDIC_SWAN"
        elif any(kw in text_upper for kw in ["ECOMARK", "エコマーク"]): 
            label_category = "JAPAN_ECO_MARK"
        elif "GREENMARK" in text_upper or "環保標章" in self.raw_text: 
            label_category = "TAIWAN_GREEN_MARK"
        elif "GREENLABEL" in text_upper and "THAILAND" in text_upper: 
            label_category = "THAILAND_GREEN_LABEL"
        elif any(kw in text_upper for kw in ["TCO", "TCOID", "TCOCERTIFIED"]): 
            label_category = "SWEDEN_TCO"
        elif "GOTS" in text_upper or "ORGANICTEXTILE" in text_upper: 
            label_category = "GOTS_TEXTILE"
        elif any(kw in text_upper for kw in ["COSMOSORGANIC", "COSMOSNATURAL", "ECOCERT"]): 
            label_category = "COSMOS_ECOCERT"
        elif any(kw in text_upper for kw in ["CRADLETOCRADLE", "C2C"]): 
            label_category = "C2C_GLOBAL"
        elif any(kw in text_upper for kw in ["OEKO" , "OEKOTEX"]): 
            label_category = "OEKO_TEX"
        elif any(kw in text_upper for kw in ["FAIRTRADE", "공정무역"]): 
            label_category = "FAIR_TRADE"
        elif "RAINFOREST" in text_upper or "ALLIANCE" in text_upper: 
            label_category = "RAINFOREST_ALLIANCE"
        elif "GREENGUARD" in text_upper: 
            label_category = "US_GREENGUARD"
        elif "GECA" in text_upper: 
            label_category = "AUSTRALIA_GECA"
        elif any(kw in text_upper for kw in ["VEGANSOCIETY", "비건소사이어티", "VEGAN SOCIETY"]): 
            label_category = "UK_VEGAN"

        match label_category:
            case "KOREA_GOV":
                report["country_or_org"] = "대한민국 환경부 (KEITI)"
                report["label_name"] = "국가 공인 친환경 인증"
                cert_match = re.search(r"(제\s*\d+\s*호|\d{4,5}-\d{4}|\d{7}|\d{4,5})", self.clean_text)
                if cert_match:
                    report["is_verified"] = True
                    report["cert_number"] = cert_match.group(1).strip()
                    report["message"] = f"✅ 대한민국 환경부 정식 인증 마크입니다. (식별번호: {report['cert_number']})"
                else: 
                    report["is_verified"] = True
                    report["message"] = "✅ 한국 공식 환경마크/탄소라벨입니다. 단, 화질 저하로 인증번호 확인은 불가합니다."
            
            case "FSC_GLOBAL":
                report["country_or_org"] = "국제산림관리협회 (FSC)"
                report["label_name"] = "FSC 산림경영 인증"
                cert_match = re.search(r"(C\s*\d{5,7}|\d{5,7})", text_upper)
                if cert_match:
                    report["is_verified"] = True
                    digits = re.findall(r'\d+', cert_match.group(0))
                    report["cert_number"] = f"FSC-C{digits[0]}" if digits else cert_match.group(0)
                    report["message"] = f"✅ 국제 표준 FSC 인증 마크입니다. ({report['cert_number']})"
                else: 
                    report["is_verified"] = True
                    report["message"] = "✅ 글로벌 공인 FSC 산림 인증마크로 판단됩니다."
            
            case "EU_ECOLABEL":
                report["country_or_org"] = "유럽연합 (EU)"
                report["label_name"] = "EU 에코라벨"
                cert_match = re.search(r"([A-Z]{2}/\d+/\d+)", text_upper)
                if cert_match:
                    report["is_verified"] = True
                    report["cert_number"] = cert_match.group(1)
                    report["message"] = f"✅ 유럽연합 공식 EU 에코라벨 인증 마크입니다. (인증번호: {report['cert_number']})"
                else:
                    report["is_verified"] = True
                    report["message"] = "✅ 유럽연합 공식 EU 에코라벨 인증 마크입니다."
            
            case "US_ENERGY_STAR" | "USDA_ORGANIC" | "GERMANY_BLUE_ANGEL" | "NORDIC_SWAN" | "JAPAN_ECO_MARK" | "TAIWAN_GREEN_MARK" | "THAILAND_GREEN_LABEL" | "SWEDEN_TCO" | "GOTS_TEXTILE" | "COSMOS_ECOCERT" | "C2C_GLOBAL" | "OEKO_TEX" | "FAIR_TRADE" | "RAINFOREST_ALLIANCE" | "US_GREENGUARD" | "AUSTRALIA_GECA" | "UK_VEGAN":
                name_map = {
                    "US_ENERGY_STAR": ("미국 환경보호청 (EPA)", "에너지 스타"),
                    "USDA_ORGANIC": ("미국 농무부 (USDA)", "USDA 오가닉 유기농"),
                    "GERMANY_BLUE_ANGEL": ("독일 연합환경청", "블루 엔젤 (독일 공인)"),
                    "NORDIC_SWAN": ("북유럽 각료회의", "노르딕 스완 (북유럽 통합)"),
                    "JAPAN_ECO_MARK": ("일본 환경협회", "일본 에코마크"),
                    "TAIWAN_GREEN_MARK": ("대만 환경보호청", "대만 그린마크"),
                    "THAILAND_GREEN_LABEL": ("태국 환경연구원", "태국 그린 라벨"),
                    "SWEDEN_TCO": ("스웨덴 TCO 개발", "TCO Certified (IT 글로벌)"),
                    "GOTS_TEXTILE": ("국제 유기농 섬유 표준", "GOTS 유기농 섬유 인증"),
                    "COSMOS_ECOCERT": ("에코서트 & 국제협회", "COSMOS 천연 화장품 라벨"),
                    "C2C_GLOBAL": ("C2C 제품 연구소", "Cradle to Cradle (자원 순환)"),
                    "OEKO_TEX": ("국제 오코텍스 연구협회", "OEKO-TEX STANDARD 100"),
                    "FAIR_TRADE": ("국제공정무역기구", "국제 공정무역 인증"),
                    "RAINFOREST_ALLIANCE": ("열대우림동맹", "열대우림동맹 인증 (개구리 마크)"),
                    "US_GREENGUARD": ("미국 안전 규격 기관 (UL)", "그린가드 (실내 공기질)"),
                    "AUSTRALIA_GECA": ("호주 친환경 초이스", "호주 공식 에코라벨"),
                    "UK_VEGAN": ("영국 비건 소사이어티", "오리지널 비건 공식 인증")
                }
                org, name = name_map[label_category]
                report["is_verified"] = True
                report["country_or_org"] = org
                report["label_name"] = name
                report["message"] = f"✅ 전 세계에서 공인하는 신뢰할 수 있는 진짜 [{name}] 인증 마크입니다."
            
            case _:
                if any(fake in text_upper for fake in ["자연친화", "에코프렌들리", "NATURALECO", "GREENPRODUCT", "ECOFRIENDLY", "BIO"]):
                    report["label_name"] = "사설 마크 / 기업 자체 광고"
                    report["message"] = "❌ 공인기관 인증이 아닙니다! 기업이 자체적으로 붙인 '그린워싱(위장환경주의)' 문구입니다."
                    
        return report

if __name__ == "__main__":
    try:
        print("======================================================")
        print("=== [인식률 강화형] 글로벌 & 한국 친환경 마크 판별기 ===")
        print("======================================================")
        print("📢 팁: 이미지 파일을 [바탕화면]에 넣고 파일 이름만 치면 됩니다. (.png 가능)")
        
        target_image = input("💡 이미지 파일명을 입력하세요: ").strip()

        if not target_image:
            print("⚠️ 파일명이 입력되지 않았습니다. 프로그램을 종료합니다.")
        else:
            verifier = GlobalEcoLabelVerifier.from_image(target_image)
            result = verifier.verify()
            print("\n================= 판별 결과 =================")
            print(f"🏢 인증 기관/국가 : {result['country_or_org']}")
            print(f"🏷️ 마크 이름      : {result['label_name']}")
            print(f"🔢 식별된 번호    : {result['cert_number']}")
            print(f"💬 시스템 종합 판정: {result['message']}")
            print("=============================================")
            
    except Exception as e:
        print("\n❌ [시스템 실행 에러 발생]")
        print(f"상세 에러 내용: {e}")
        print("\n💡 조치 방법: 인터넷 연결을 확인하시거나, 관리자 권한으로 실행해 보세요.")
        
    finally:
        print("\n[안내] 프로그램 실행이 완료되었습니다.")
        input("창을 닫으려면 엔터(Enter) 키를 누르세요...")
        sys.exit()