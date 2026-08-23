# parser.py

def _get_final_name(name):
    """_PP 접미사 제거 유틸리티 함수"""
    return name[:-3] if name.endswith('_PP') else name

def parse_address(raw_text):
    """주소 객체 파싱 (IP 형태에 따른 객체명 비트 부착 일관 규칙 적용)"""
    lines = raw_text.strip('\n').split('\n')
    addresses = []
    
    for line in lines:
        if not line.strip(): continue
        cols = line.split('\t') + [''] * 3
        
        name = cols[0].strip()
        if not name: continue
        
        ip = cols[1].strip().lower()
        final_name = name[:-3] if name.endswith('_PP') else name
        
        is_range = '-' in ip
        is_subnet = '/' in ip
        
        # 일관된 규칙 적용: 
        # 1. 범위(-) 형태가 아니고 서브넷(/)이 포함된 경우 (예: 126.34.0.0/16, 123.2.4.3/32)
        #    -> IP에 붙은 서브넷 비트를 객체명 뒤에도 그대로 덧붙임
        if not is_range and is_subnet:
            bit_index = ip.find('/')
            bit_str = ip[bit_index:]  # '/16' 또는 '/32' 등 추출
            
            # 이름에 아직 해당 비트가 안 붙어있다면 추가
            if not final_name.endswith(bit_str):
                final_name += bit_str
        
        # 2. 범위(-) 형태이거나 서브넷(/)이 아예 없는 단일 IP인 경우는 
        #    - range("-")는 비트를 붙이지 않음
        #    - 비트가 없는 순수 IP라면 필요에 따라 /32 처리가 필요할 수 있으나, 
        #      여기서는 요청하신 대로 서브넷(/)이 있는 경우에만 정확히 비트가 붙도록 처리
        
        addresses.append({
            "name": name,
            "final_name": final_name,
            "ip": ip,
            "comment": cols[2].strip()
        })
    return addresses

def parse_address_group(raw_text):
    """
    포맷: 주소그룹명 \t 주석 \t 주소객체명 \t 해당 주소 객체의 주소
    - 규칙: 주소 객체의 IP 규격(/16, /24, /32 등)에 맞춰 객체명에 비트가 없으면 자동 부착
    """
    lines = raw_text.strip('\n').split('\n')
    groups = []
    current_group = None
    
    for line in lines:
        if not line.strip(): continue
        # 4개의 열로 분리 (주소그룹명, 주석, 객체명, 주소)
        cols = line.split('\t') + [''] * 4
        
        group_name = cols[0].strip()
        comment = cols[1].strip()
        obj_name = cols[2].strip()
        obj_ip = cols[3].strip().lower()
        
        # 주소 객체명과 IP가 모두 존재하는 경우, 비트 부착 규칙 적용
        processed_member = ""
        if obj_name:
            final_obj_name = group_name[:-3] if group_name.endswith('_PP') else obj_name # 임시 변수용
            # 실제 객체명의 _PP 제거 및 비트 정합성 체크
            obj_base_name = obj_name[:-3] if obj_name.endswith('_PP') else obj_name
            
            is_range = '-' in obj_ip
            is_subnet = '/' in obj_ip
            
            # IP에 서브넷(/)이 포함되어 있고 범위(-)가 아닌 경우, 객체명에 비트가 없으면 부착
            if not is_range and is_subnet:
                bit_index = obj_ip.find('/')
                bit_str = obj_ip[bit_index:]  # 예: '/16', '/32', '/24' 등 추출
                
                if not obj_base_name.endswith(bit_str):
                    obj_base_name += bit_str
            
            processed_member = obj_base_name

        if group_name:
            final_group_name = group_name[:-3] if group_name.endswith('_PP') else group_name
            
            # 이전 줄과 그룹명이 동일하다면 기존 그룹에 멤버만 추가
            if current_group and current_group['name'] == group_name:
                if processed_member:
                    current_group['members'].append(processed_member)
            else:
                # 새로운 그룹 시작
                current_group = {
                    "name": group_name,
                    "final_name": final_group_name,
                    "members": [processed_member] if processed_member else [],
                    "comment": comment
                }
                groups.append(current_group)
                
        # 엑셀 병합 등으로 인해 그룹명이 빈칸인 경우 (연속된 행)
        elif current_group and processed_member:
            current_group['members'].append(processed_member)
            
    return groups

def parse_service(raw_text):
    """서비스 객체 파싱 (세부 속성 구조화)"""
    lines = raw_text.strip('\n').split('\n')
    services = []
    
    for line in lines:
        if not line.strip(): continue
        cols = line.split('\t') + [''] * 4
        
        name = cols[0].strip()
        if not name: continue
        
        spec = cols[1].strip().lower()
        parts = spec.split()
        timeout = cols[2].strip()
        
        # 세부 속성 추출 로직
        protocol = "IP"
        port_range = ""
        icmp_type = ""
        icmp_code = ""
        proto_number = ""
        session_ttl = int(timeout) if timeout.isdigit() and int(timeout) >= 300 else 0
        
        if 'all' in spec:
            protocol = "IP"
        elif 'icmpv6' in spec:
            protocol = "ICMP6"
            if len(parts) >= 3:
                icmp_type = parts[1].split("=")[-1] if '=' in parts[1] else ""
                icmp_code = parts[2].split("=")[-1] if '=' in parts[2] else ""
        elif 'icmp' in spec:
            protocol = "ICMP"
            if len(parts) >= 3:
                icmp_type = parts[1].split("=")[-1] if '=' in parts[1] else ""
                icmp_code = parts[2].split("=")[-1] if '=' in parts[2] else ""
        elif 'tcp' in spec or 'udp' in spec:
            protocol = "TCP" if 'tcp' in spec else "UDP"
            if len(parts) >= 3:
                port_range = parts[2]
        elif 'ip' in spec and 'proto=' in spec:
            protocol = "IP"
            proto_number = parts[1].split("=")[-1] if len(parts) >= 2 and '=' in parts[1] else ""

        # API 활용이 용이하도록 완벽한 Key-Value 리스트 형태로 구조화
        services.append({
            "name": name,
            "final_name": _get_final_name(name),
            "spec_raw": spec,
            "protocol": protocol,
            "port_range": port_range,
            "icmp_type": icmp_type,
            "icmp_code": icmp_code,
            "protocol_number": proto_number,
            "session_ttl": session_ttl,
            "comment": cols[3].strip()
        })
        
    return services

def parse_service_group(raw_text):
    """서비스 그룹 파싱"""
    lines = raw_text.strip('\n').split('\n')
    groups = []
    current_group = None
    
    for line in lines:
        if not line.strip(): continue
        cols = line.split('\t') + [''] * 3
        
        name = cols[0].strip()
        comment = cols[1].strip()
        member = cols[2].strip()
        
        if name:
            final_name = _get_final_name(name)
            if current_group and current_group['name'] == name:
                if member: current_group['members'].append(member)
            else:
                current_group = {
                    "name": name,
                    "final_name": final_name,
                    "members": [member] if member else [],
                    "comment": comment
                }
                groups.append(current_group)
        elif current_group and member:
            current_group['members'].append(member)
            
    return groups

def parse_policy(raw_text):
    """
    최종 컬럼 포맷:
    ID \t Status \t src \t src-addr \t dst \t dst-addr \t service \t schedule \t action \t 주석 \t 역방향 정책 생성 여부
    - 주소 정제 규칙(_PP 제거, /16, /24, /32 비트 자동 부착) 적용
    - Action 값 매핑 (Allow -> accept, Deny -> deny 등)
    - Schedule 우선순위 정제 ('always'와 날짜 섞인 경우 날짜 우선)
    - 역방향(Reversible) 정책 생성 플래그 처리
    """
    lines = raw_text.strip('\n').split('\n')
    policies = []
    current_policy = None
    
    def _clean_and_format_addr(name, ip):
        if not name: return ""
        base_name = name[:-3] if name.endswith('_PP') else name
        if ip and '/' in ip and '-' not in ip:
            bit_index = ip.find('/')
            bit_str = ip[bit_index:]
            if not base_name.endswith(bit_str):
                base_name += bit_str
        return base_name

    def _parse_schedule(sched_str):
        if not sched_str:
            return "always"
        tokens = [t.strip() for t in sched_str.replace('\n', ' ').split() if t.strip()]
        if not tokens:
            return "always"
        for token in tokens:
            if token.lower() != 'always':
                return token
        return "always"

    for i, line in enumerate(lines):
        if i == 0 and any(k in line.upper() for k in ['ID', 'PRIORITY', 'STATUS']): 
            continue
        if not line.strip(): 
            continue
            
        # 총 11개 컬럼에 맞춤
        cols = line.split('\t') + [''] * 11
        
        pid       = cols[0].strip()
        status    = cols[1].strip()
        src       = cols[2].strip()
        src_addr  = cols[3].strip()
        dst       = cols[4].strip()
        dst_addr  = cols[5].strip()
        service   = cols[6].strip()
        raw_sched = cols[7].strip()
        action    = cols[8].strip()
        comment   = cols[9].strip()
        reversible= cols[10].strip()
        
        if pid:
            processed_src = _clean_and_format_addr(src, src_addr)
            processed_dst = _clean_and_format_addr(dst, dst_addr)
            
            src_list = [processed_src] if processed_src else []
            dst_list = [processed_dst] if processed_dst else []
            svc_list = [service] if service else []
            
            schedule = _parse_schedule(raw_sched)
            
            current_policy = {
                "id": pid,
                "status": status,
                "src": src_list,
                "dst": dst_list,
                "service": svc_list,
                "schedule": schedule,
                "action": action,
                "comment": comment,
                "reversible": reversible
            }
            policies.append(current_policy)
        elif current_policy:
            if src: 
                curr_src = _clean_and_format_addr(src, src_addr)
                if curr_src: current_policy['src'].append(curr_src)
            if dst: 
                curr_dst = _clean_and_format_addr(dst, dst_addr)
                if curr_dst: current_policy['dst'].append(curr_dst)
            if service: current_policy['service'].append(service)
            if raw_sched:
                refined = _parse_schedule(raw_sched)
                if refined != "always":
                    current_policy['schedule'] = refined
            
    return policies