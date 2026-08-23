import json

def export_to_json(data):
    return json.dumps(data, ensure_ascii=False, indent=2)

def export_address_cli(addresses):
    res = []
    for addr in addresses:
        res.append(f'edit "{addr["final_name"]}"')
        ip = addr["ip"]
        
        if '-' in ip:
            start, end = ip.split('-')
            res.extend([
                'set type iprange', 
                f'set start-ip {start.strip()}', 
                f'set end-ip {end.replace("/32","").strip()}'
            ])
        else:
            subnet = ip if '/' in ip else f'{ip}/32'
            res.append(f'set subnet {subnet}')
            
        if addr["comment"]: 
            res.append(f'set comment "{addr["comment"]}"')
            
        res.append('next\n')
    return '\n'.join(res)

def export_address_group_cli(groups):
    res = []
    for grp in groups:
        res.append(f'edit "{grp["final_name"]}"')
        
        for member in grp['members']:
            # 원본 자바 로직 반영: 범위(-)나 서브넷(/) 형태가 아니면 /32 부착
            mem_str = f'{member}/32' if not ('-' in member or '/' in member) else member
            res.append(f'append member "{mem_str}"')
            
        if grp["comment"]: 
            res.append(f'set comment "{grp["comment"]}"')
            
        res.append('next\n')
        
    return '\n'.join(res)

def export_service_cli(services):
    res = []
    for svc in services:
        res.append(f'edit "{svc["final_name"]}"')
        
        protocol = svc.get('protocol', 'IP')
        port_range = svc.get('port_range', '')
        proto_num = svc.get('protocol_number', '')
        icmp_type = svc.get('icmp_type', '')
        icmp_code = svc.get('icmp_code', '')
        session_ttl = svc.get('session_ttl', 0)
        
        # 1. 프로토콜 설정
        if protocol == "IP":
            if proto_num:
                res.append('set protocol IP')
                res.append(f'set protocol-number {proto_num}')
            else:
                res.append('set protocol IP')
        elif protocol == "ICMP6":
            res.append('set protocol ICMP6')
            if icmp_type: res.append(f'set icmptype {icmp_type}')
            if icmp_code: res.append(f'set icmpcode {icmp_code}')
        elif protocol == "ICMP":
            res.append('set protocol ICMP')
            if icmp_type: res.append(f'set icmptype {icmp_type}')
            if icmp_code: res.append(f'set icmpcode {icmp_code}')
        elif protocol == "TCP":
            # TCP는 포트 설정 시 프로토콜이 자동 적용되므로 생략 가능
            if port_range:
                res.append(f'set tcp-portrange {port_range}')
        elif protocol == "UDP":
            if port_range:
                res.append(f'set udp-portrange {port_range}')
                
        # 2. 타임아웃 설정 (300 이상일 때만)
        if session_ttl >= 300:
            res.append(f'set session-ttl {session_ttl}')
            
        # 3. 주석 처리
        if svc.get("comment"):
            res.append(f'set comment "{svc["comment"]}"')
            
        res.append('next\n')
        
    return '\n'.join(res)

def export_service_group_cli(groups):
    res = []
    for grp in groups:
        res.append(f'edit "{grp["final_name"]}"')
        for member in grp['members']:
            res.append(f'append member "{member}"')
            
        if grp["comment"]: 
            res.append(f'set comment "{grp["comment"]}"')
            
        res.append('next\n')
    return '\n'.join(res)

def export_policy_cli(policies):
    res = []
    current_auto_id = 1  
    
    def format_all_append(append_command, items, default_val):
        """모든 항목을 append 명령어로 한 줄씩 생성하는 헬퍼 함수"""
        lines = []
        if not items:
            # 항목이 없을 경우 기본값 세팅
            cmd_prefix = append_command.replace('append', 'set')
            lines.append(f'{cmd_prefix} {default_val}')
            return lines
            
        # 모든 항목을 각각 append 명령어로 처리
        for item in items:
            lines.append(f'{append_command} "{item}"')
            
        return lines

    for pol in policies:
        base_id = pol["id"] if pol["id"] else str(current_auto_id)
        
        # 1. 정방향 정책 생성
        res.append(f'edit {base_id}')
        res.append(f'set name "{base_id}"')
        
        status_val = pol.get('status', '')
        if status_val:
            status = 'enable' if status_val.lower() in ['yes', 'y', 'true', '1', 'enable'] else 'disable'
            res.append(f'set status {status}')
            
        res.append('set srcintf "any"')
        res.append('set dstintf "any"')
        
        # srcaddr 모두 append 적용
        src_items = pol.get('src', [])
        res.extend(format_all_append('append srcaddr', src_items, '"all"'))
        
        # dstaddr 모두 append 적용
        dst_items = pol.get('dst', [])
        res.extend(format_all_append('append dstaddr', dst_items, '"all"'))
        
        # service 모두 append 적용
        svc_items = pol.get('service', pol.get('svc', []))
        res.extend(format_all_append('append service', svc_items, '"ALL"'))
        
        schedule = pol.get('schedule', 'always')
        res.append(f'set schedule "{schedule}"')
        
        action_val = pol.get('action', '').lower()
        if action_val:
            if action_val in ['allow', 'accept', 'y']:
                act = 'accept'
            elif action_val in ['deny', 'block', 'drop']:
                act = 'deny'
            else:
                act = action_val
            res.append(f'set action {act}')
            
        if pol.get('comment'): 
            res.append(f'set comments "{pol["comment"]}"')
            
        res.append('next\n')
        
        try:
            current_auto_id = int(base_id) + 1
        except ValueError:
            current_auto_id += 1
            
        # 2. 역방향(Reversible) 정책 생성 여부 확인
        rev_flag = pol.get('reversible', '').lower()
        if rev_flag in ['yes', 'y', 'true', '1']:
            rev_id = str(current_auto_id)
            rev_name = f"{base_id}-reverse"
            
            res.append(f'edit {rev_id}')
            res.append(f'set name "{rev_name}"')
            
            if status_val:
                res.append(f'set status {status}')
                
            res.append('set srcintf "any"')
            res.append('set dstintf "any"')
            
            # 역방향이므로 src와 dst를 서로 바꿔서 모두 append 적용
            res.extend(format_all_append('append srcaddr', dst_items, '"all"'))
            res.extend(format_all_append('append dstaddr', src_items, '"all"'))
            res.extend(format_all_append('append service', svc_items, '"ALL"'))
            
            res.append(f'set schedule "{schedule}"')
            
            if action_val:
                res.append(f'set action {act}')
                
            rev_comment = f"{pol['comment']} (Reversible)" if pol['comment'] else "Reversible Policy"
            res.append(f'set comments "{rev_comment}"')
            res.append('next\n')
            
            current_auto_id += 1
            
    return '\n'.join(res)