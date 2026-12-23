from docx import Document
d=Document('12-project-explained.docx')
txt='\n'.join(p.text for p in d.paragraphs)
stale=['没有 GPU 训练预算','20 页研究报告','本地没有能跑 vLLM 的 GPU','训练层为 0']
for s in stale: print('STALE?',s,txt.count(s))
new=['2.4 核心推导','边际收益 = 2γ·c_i/B','C 对 c_i 的变化率 = 0','两段做，而不是一上来就烧钱','条件性有效','审计型复现']
for s in new: print('NEW',s,txt.count(s))
print('chars',len(txt))
