import parser
import exporter
from datetime import datetime
import os

def get_multiline_input(title, guide_text):
    print(f"\n=======================================")
    print(f" [{title}] 데이터 입력 안내")
    print(f"---------------------------------------")
    print(f" {guide_text}")
    print(f"---------------------------------------")
    print(f" 엑셀 데이터를 붙여넣은 뒤,")
    print(f" 마지막 줄에 'END'를 입력하고 엔터를 누르세요.")
    print(f"=======================================\n")
    
    raw_lines = []
    while True:
        try:
            line = input()
            if line.strip().upper() == 'END': break
            raw_lines.append(line)
        except EOFError: break
    return '\n'.join(raw_lines)

def main():
    # 작업 번호에 따른 객체 이름 및 입력 가이드 매핑
    object_info = {
        '1': {
            'name': 'Address',
            'guide': '포맷: [주소객체명] \\t [IP주소 또는 대역/서브넷] \\t [주석]\n 예시: test   1.2.3.4/32   UTM'
        },
        '2': {
            'name': 'AddressGroup',
            'guide': '포맷: [주소그룹명] \\t [주석] \\t [주소객체명] \\t [해당 주소 객체의 주소]\n 예시: GRP_TEST   내부그룹용   test1   192.168.1.10/24'
        },
        '3': {
            'name': 'Service',
            'guide': '포맷: [NAME] \\t [SVC SPEC] \\t [TIMEOUT] \\t [DESC]\n 예시: ANSI_C12   tcp 1-65535 1153-1153   432000   ANSI_C12'
        },
        '4': {
            'name': 'ServiceGroup',
            'guide': '포맷: [그룹명] \\t [멤버] \\t [설명]'
        },
        '5': {
            'name': 'Policy',
            'guide': '포맷: [ID] \\t [상태(Yes/No)] \\t [출발지] \\t [목적지] \\t [서비스] \\t [액션] \\t [설명]'
        }
    }

    while True:
        print("\n=======================================")
        print(" FortiGate CLI / JSON 자동 생성기 (Excel 지원) ")
        print("=======================================")
        print("1. Address (주소)")
        print("2. Address Group (주소 그룹)")
        print("3. 서비스 (Service)")
        print("4. 서비스 그룹 (Service Group)")
        print("5. 방화벽 정책 (Policy)")
        print("0. 종료")
        print("=======================================")
        
        choice = input("작업 번호를 선택하세요: ").strip()
        
        if choice == '0':
            print("프로그램을 종료합니다.")
            break
            
        if choice not in object_info:
            print("잘못된 선택입니다. 다시 선택해주세요.")
            continue

        info = object_info[choice]
        raw_text = get_multiline_input(info['name'], info['guide'])
        
        if not raw_text.strip():
            print("입력된 데이터가 없습니다.")
            continue
            
        data = None
        cli_output = ""
        
        # 선택에 따른 파싱 및 CLI 생성
        if choice == '1':
            data = parser.parse_address(raw_text)
            cli_output = exporter.export_address_cli(data)
        elif choice == '2':
            data = parser.parse_address_group(raw_text)
            cli_output = exporter.export_address_group_cli(data)
        elif choice == '3':
            data = parser.parse_service(raw_text)
            cli_output = exporter.export_service_cli(data)
        elif choice == '4':
            data = parser.parse_service_group(raw_text)
            cli_output = exporter.export_service_group_cli(data)
        elif choice == '5':
            data = parser.parse_policy(raw_text)
            cli_output = exporter.export_policy_cli(data)
            
        json_output = exporter.export_to_json(data)
        
        # 터미널 출력
        print("\n[JSON 출력]")
        print(json_output)
        print("\n[CLI Config 출력]")
        print(cli_output)

        # 파일 분리 저장 로직
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        obj_name = info['name']
        
        txt_filename = f"{obj_name}-{timestamp}.txt"
        json_filename = f"{obj_name}-{timestamp}.json"
        
        try:
            with open(txt_filename, 'w', encoding='utf-8') as f_txt:
                f_txt.write(f"# FortiGate {obj_name} Config Export\n")
                f_txt.write(f"# Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f_txt.write(cli_output)
            
            with open(json_filename, 'w', encoding='utf-8') as f_json:
                f_json.write(json_output)
                
            print("\n" + "="*50)
            print(f"✅ CLI 파일 저장 완료: {os.path.abspath(txt_filename)}")
            print(f"✅ JSON 파일 저장 완료: {os.path.abspath(json_filename)}")
            print("="*50)
            
        except Exception as e:
            print(f"\n❌ 파일 저장 중 오류가 발생했습니다: {e}")

if __name__ == "__main__":
    main()