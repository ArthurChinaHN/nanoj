import re
from typing import List, Dict
from docx import Document

class WordExamExtractor:
    def __init__(self):
        self.question_pattern = re.compile(
            r'(\d+)\.\s*(.*?)\s*\((.*?)\)\s*\n'  # 题号、题目、分数
            r'([\s\S]*?)'                        # 题干内容（含图片）
            r'(?=\n\d+\.|\Z)'                    # 结束条件
        )
        self.option_pattern = re.compile(
            r'[-•]?\s*([A-D])[\.、]\s*(.*?)\s*'   # 选项标签和内容
            r'(?=\n[-•]?\s*[A-D][\.、]|\Z)'      # 结束条件
        )
        self.image_pattern = re.compile(
            r'<图片:\s*(.*?)\s*>',               # 匹配图片标记
            re.IGNORECASE
        )

    def extract_from_docx(self, file_path: str) -> List[Dict]:
        """从Word文档提取题目信息"""
        doc = Document(file_path)
        full_text = '\n'.join([para.text for para in doc.paragraphs])
        return self.extract_from_text(full_text)

    def extract_from_text(self, text: str) -> List[Dict]:
        """从纯文本提取题目信息"""
        questions = []
        
        for match in re.finditer(self.question_pattern, text):
            question = {
                'number': int(match.group(1)),
                'content': match.group(2).strip(),
                'score': float(match.group(3).replace('分', '')),
                'images': self._extract_images(match.group(4)),
                'options': self._extract_options(match.group(4))
            }
            questions.append(question)
        return questions

    def _extract_images(self, text: str) -> List[str]:
        """提取图片信息"""
        return [img.group(1) for img in re.finditer(self.image_pattern, text)]

    def _extract_options(self, text: str) -> List[Dict]:
        """提取选项信息"""
        options = []
        for match in re.finditer(self.option_pattern, text):
            option = {
                'label': match.group(1),
                'content': match.group(2).strip(),
                'images': self._extract_images(match.group(2))
            }
            options.append(option)
        return options

    def batch_extract(self, file_paths: List[str]) -> Dict[str, List[Dict]]:
        """批量提取多个文档"""
        results = {}
        for path in file_paths:
            try:
                results[path] = self.extract_from_docx(path)
            except Exception as e:
                results[path] = {'error': str(e)}
        return results

# 测试用例
def test_extractor():
    sample_text = """
    1.小猫位置在舞台中心,点击一次小猫后能前进10步的程序为?()
    (2分)
    <图片:cat_image1.png>
    -A.当角色被点击时，移动10步 <图片:option1_img.png>
    -B.当绿旗被点击时，移动10步
    -C.当背景切换到...时，移动10步 <图片:option3_img.png>
    -D.当按下空格键时，移动10步
    
    2.快速切换到下一个背景图片应该使用哪个积木?()
    (3分)
    <图片:bg_image.png>
    -A.下一个背景
    -B.切换到背景... <图片:bg_option.png>
    -C.播放声音...
    -D.说...秒
    """
    
    extractor = WordExamExtractor()
    questions = extractor.extract_from_text(sample_text)
    
    # 打印提取结果
    for q in questions:
        print(f"题号: {q['number']}")
        print(f"题目: {q['content']}")
        print(f"分数: {q['score']}分")
        print(f"题干图片: {q['images']}")
        print("选项:")
        for opt in q['options']:
            print(f"  {opt['label']}. {opt['content']} [图片: {opt['images']}]")
        print("-" * 40)

if __name__ == '__main__':
    extractor = WordExamExtractor()
    questions = extractor.extract_from_docx('sc2106.docx')
    print(questions)