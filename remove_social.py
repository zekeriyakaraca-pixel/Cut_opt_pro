import json

with open('CutOptPro_Video_Workflow.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# Identify nodes to remove
nodes_to_remove = []
for node in data.get('nodes', []):
    if 'blotato' in node.get('type', '').lower():
        nodes_to_remove.append(node['name'])
    if node['name'] in ['Merge1', 'Step 5 - Publishing']: # We will keep a modified sticky note, or just remove it. Wait, I'll modify the sticky note below
        pass # we don't strictly ban 'Step 5' since we will edit it

nodes_to_remove.extend(['Merge1'])

# Find blotato nodes
for node in data.get('nodes', []):
    if 'blotato' in node.get('type', '').lower():
        if node['name'] not in nodes_to_remove:
            nodes_to_remove.append(node['name'])

# Update nodes list
new_nodes = []
for node in data.get('nodes', []):
    if node['name'] in nodes_to_remove:
        continue
    
    # Update sticky notes related to publishing
    if node['type'] == 'n8n-nodes-base.stickyNote':
        content = node.get('parameters', {}).get('content', '')
        if 'STEP 5: PUBLISHING' in content:
            node['parameters']['content'] = "# ✅ STEP 5: TAMAMLANDI\n\nVideolar Veo tarafindan uretilir ve doğrudan Google Drive klasörünüze MP4 formatında kaydedilir. (Otomatik sosyal medya paylasimi iptal edilmistir)."
        if 'STEP 1: PREREQUISITES' in content:
            new_content = content.replace("4. **Blotato (Social Media Publishing)**", "4. ~~Blotato~~ (Devre dışı bırakıldı)")
            node['parameters']['content'] = new_content
            
    new_nodes.append(node)
data['nodes'] = new_nodes

# Clean connections
new_connections = {}
for src, connections_list in data.get('connections', {}).items():
    if src in nodes_to_remove:
        continue
        
    main_conns = []
    for conn_array in connections_list.get('main', []):
        filtered_array = [target for target in conn_array if target['node'] not in nodes_to_remove]
        main_conns.append(filtered_array)
    
    new_connections[src] = {"main": main_conns}

data['connections'] = new_connections

# Modify title
data['name'] = "🎬 CutOpt Pro - AI Video Generation (No Social Publish)"

with open('CutOptPro_Video_Workflow_NoSocial.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
