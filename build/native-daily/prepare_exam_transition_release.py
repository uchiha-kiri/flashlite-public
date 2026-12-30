"""Prepare local deployment tooling and updated instructions, without installing."""
from pathlib import Path

out = Path(__file__).resolve().parent
root = out.parents[1]
doc = (root / '日常任务试用说明.txt').read_text('utf8')
old = '   领取奖励并退出后，保存当天完成记录。随机选择不会写成题库正确答案。'
assert old in doc
doc = doc.replace(old, '   每次启动都读取游戏当前题目／领奖状态，有题就答，奖励已领取则退出。\n'
                      '   本地完成记录仅作历史，不再按自然日跳过。随机选择不会写成题库正确答案。')
old = '    正在扫荡则等待，不点击取消。随后组队忍考扫荡、确认奖励，单人免费重置后扫荡。'
assert old in doc
doc = doc.replace(old, old + '\n    单人／组队切页先等待游戏淡入动画结束，再确认目标页面及数据已就绪后继续。')
doc = doc.replace('新增任务默认未勾选。忍者测验完成记录按北京时间自然日失效。',
                  '新增任务默认未勾选。旧“跳过今日测验”设置不再生效，实际游戏状态决定是否答题。')
(out / 'exam-transition-日常任务试用说明.txt').write_text(doc, 'utf8')

code = (out / 'deploy_timed_resources.py').read_text('utf8')
code = code.replace('timed-resources', 'exam-transition')
code = code.replace("('resource-free','resource-forge','resource-mine','resource-guards','exam-deferred')",
                    "('exam-transition','quiz-state','exam-deferred')")
code = code.replace('x64-shared-exam-transition-20261101', 'x64-shared-exam-quiz-20261101')
start = code.index("        changes=[")
end = code.index("    manifest.write_text", start)
code = code[:start] + '''        changes=['Wait for the original exam page tween to finish before switching, resetting or sweeping',
        'Acknowledge target exam panel visibility and data; resume an already open team exam panel',
        'Quiz reads live game state every run; local completion receipts never skip remaining questions',
        'Retire legacy skip-today setting while preserving account selections and completion history'])
''' + code[end:]
code = code.replace('automation_timed_resources=True,automation_resource_interval_seconds=1800,automation_resource_default_forge=4,automation_timed_resources_manifest=str(manifest)',
                    'automation_exam_transition_guard=True,automation_quiz_live_eligibility=True,automation_exam_quiz_manifest=str(manifest)')
(out / 'deploy_exam_transition.py').write_text(code, 'utf8')
print('Prepared exam/quiz installer and instructions; no installed files changed.')
