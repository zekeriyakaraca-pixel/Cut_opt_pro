import json

with open('workflow_raw_pretty.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# Update Workflow Name
data['name'] = "🎬 CutOpt Pro - AI Video & Social Media Automation (Veo 3.1)"

# Find and update GPT-4 Node
for node in data.get('nodes', []):
    if node['name'] == 'GPT-4 API Call':
        # Modify System Prompt
        node['parameters']['messages']['values'][0]['content'] = "You are a professional B2B software video marketer and AI prompt engineer."
        
        # Modify User Prompt
        node['parameters']['messages']['values'][1]['content'] = "=We are creating a promotional video for CutOpt Pro (an industrial cutting optimization software). The scene focuses on: {{ $json.idea }}. Write a cinematic 8-second video prompt for Veo 3.1 to smoothly animate the software UI screenshots (e.g. 'Smooth camera pan across a modern dark-themed software interface showing optimization graphs, high tech, glowing blue accents, professional, 4k resolution'). Return JSON with: prompt (150-200 words), caption (social media text promoting CutOpt Pro 15-day free trial with emojis), hashtags (array of 5-8 tags like #CutOptPro #Optimization)."

with open('CutOptPro_Video_Workflow.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
