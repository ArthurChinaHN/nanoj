from docx import Document

# 读取.docx文件
doc = Document('nanoj/backend/app/utils/sc2106.docx')
for para in doc.paragraphs:
    print(para.text)