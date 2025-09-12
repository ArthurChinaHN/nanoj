import $ from 'jquery';
window.$ = $;
window.jQuery = $;
import '/node_modules/bootstrap/dist/js/bootstrap.bundle.min.js';

import '/node_modules/bootstrap/dist/css/bootstrap.min.css';


/* ================== 工具：文件转 base64 ================== */
function fileToBase64(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = reject;
        reader.readAsDataURL(file);
    });
}

/* ================== 提交：构造 JSON 并上传 ================== */
$('#examForm').on('submit', async function (e) {
    e.preventDefault();

    // 1. 收集试卷基本信息
    const paper = {
        institution_code: $('#institution').val(),
        level_number: parseInt($('#level').val()),
        language_code: $('#language').val(),
        exam_year: parseInt($('input[name=exam_year]').val()),
        exam_month: parseInt($('#exam_month').val())
    };

    // 2. 收集所有题目
    const questions = [];
    $('.question-block').each(function () {
        const $q = $(this);

        // 题干图片 base64
        const $qImages = $q.find('.question-image');
        let qBase64 = '';
        if ($qImages.length && $qImages[0].files.length) {
            qBase64 = $qImages[0].files[0]; // 只取第一张
        }

        // 选项
        const options = [];
        // 文本选项
        $q.find('.text-option-row').each(function () {
            const $row = $(this);
            options.push({
                option_label: $row.find('input[name="option_label[]"]').val(),
                option_text: $row.find('input[name="option_text[]"]').val(),
                is_correct: $row.find('input[name="is_correct[]"]').is(':checked'),
                image_base64: null
            });
        });
        // 图片选项
        const imgOptPromises = $q.find('.img-option-row').map(async function () {
            const $row = $(this);
            const $file = $row.find('.img-option-image')[0];
            let imgBase64 = null;
            if ($file && $file.files.length) {
                imgBase64 = await fileToBase64($file.files[0]);
            }
            return {
                option_label: $row.find('input[name="img_option_label[]"]').val(),
                option_text: '', // 图片选项无文字
                is_correct: $row.find('input[name="img_is_correct[]"]').is(':checked'),
                image_base64: imgBase64
            };
        }).get();

        const imgOpts = await Promise.all(imgOptPromises);
        options.push(...imgOpts);

        // 题干图片 Promise
        let qImg = null;
        if ($qImages.length && $qImages[0].files.length) {
            qImg = await fileToBase64($qImages[0].files[0]);
        }

        questions.push({
            ...paper,
            question_number: parseInt($q.find('input[name="question_number"]').val()),
            question_type: $q.find('select[name="question_type"]').val(),
            content_text: $q.find('textarea[name="content_text"]').val(),
            content_html: '',
            score: parseFloat($q.find('input[name="score"]').val()),
            difficulty: parseInt($q.find('input[name="difficulty"]').val() || 1),
            standard_answer: $q.find('input[name="standard_answer"]').val(),
            answer_analysis: $q.find('input[name="answer_analysis"]').val(),
            knowledge_points: $q.find('input[name="knowledge_points"]').val(),
            image_base64: qImg,
            options: options
        });
    });

    // 3. 批量提交
    try {
        const res = await fetch('/add_question_with_options', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(questions)
        });
        const result = await res.json();
        alert(result.msg || '提交成功！');
    } catch (e) {
        alert('提交失败：' + e.message);
    }
});