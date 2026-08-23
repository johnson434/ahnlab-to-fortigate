import unittest
import os
import parser
import exporter

class TestFortiGateAutomation(unittest.TestCase):
    
    def setUp(self):
        """테스트에 사용할 res 디렉터리 경로 설정"""
        self.res_dir = "res"
        os.makedirs(self.res_dir, exist_ok=True)
        
    def test_address_parser_and_exporter(self):
        """Address 파싱 및 CLI/JSON 변환 테스트"""
        test_file_path = os.path.join(self.res_dir, "TEST-ADDRESS.txt")
        
        # 테스트 파일이 없으면 임시로 생성
        if not os.path.exists(test_file_path):
            with open(test_file_path, 'w', encoding='utf-8') as f:
                f.write("test_addr1_PP\t192.168.1.0/24\t테스트주소1\n")
                f.write("test_addr2\t10.0.0.5/32\t테스트주소2\n")
                f.write("test_range\t192.168.2.1-192.168.2.10\t범위주소\n")
                
        # 1. 파일 읽기
        with open(test_file_path, 'r', encoding='utf-8') as f:
            raw_text = f.read()
            
        # 2. 파싱 실행
        parsed_data = parser.parse_address(raw_text)
        
        # 검증: _PP 제거 및 비트 부착 규칙 확인
        self.assertEqual(parsed_data[0]['final_name'], "test_addr1/24")
        self.assertEqual(parsed_data[1]['final_name'], "test_addr2/32")
        self.assertEqual(parsed_data[2]['final_name'], "test_range") # range는 비트 미부착
        
        # 3. CLI 및 JSON 익스포트 검증
        cli_result = exporter.export_address_cli(parsed_data)
        json_result = exporter.export_to_json(parsed_data)
        
        self.assertIn('edit "test_addr1/24"', cli_result)
        self.assertIn('set subnet 192.168.1.0/24', cli_result)
        self.assertIn('test_addr2/32', json_result)
        
        print("✅ Address 단위 테스트 성공!")

    def test_policy_reversible_parser(self):
        """정책 Reversible 및 append 방식 테스트"""
        raw_policy = "1\tyes\tSRC_GRP1\t\tDST_GRP1\t\tALL\t260724_270228\tAllow\t테스트정책\tyes"
        
        parsed_policies = parser.parse_policy(raw_policy)
        self.assertEqual(len(parsed_policies), 1)
        self.assertEqual(parsed_policies[0]['reversible'], "yes")
        
        cli_result = exporter.export_policy_cli(parsed_policies)
        
        # 정방향 및 역방향(set name *-reverse) 생성 확인
        self.assertIn('edit 1', cli_result)
        self.assertIn('set name "1"', cli_result)
        self.assertIn('edit 2', cli_result)
        self.assertIn('set name "1-reverse"', cli_result)
        
        print("✅ Policy Reversible & Append 단위 테스트 성공!")

if __name__ == '__main__':
    unittest.main()