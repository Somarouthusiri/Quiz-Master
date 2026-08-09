// Dynamic Quiz Builder

let questionCount = 0;

function createQuestionHTML(index) {
  return `
    <div class="question-block" id="questionBlock_${index}" data-q-index="${index}">
      <div class="question-header">
        <span class="question-badge">Question #${index}</span>
        <button type="button" class="btn btn-danger btn-sm" onclick="removeQuestion(${index})">
          <i class="fas fa-trash"></i> Remove
        </button>
      </div>

      <div class="form-group">
        <label class="form-label">Question Text *</label>
        <input type="text" class="form-control question-text-input" placeholder="e.g. What does CSS stand for?" required>
      </div>

      <div class="form-group">
        <label class="form-label">Options (Select the radio button for the correct answer) *</label>
        <div class="options-container" id="optionsContainer_${index}">
          <div class="option-row">
            <input type="radio" name="correct_opt_${index}" class="option-radio" value="0" checked title="Mark as correct answer">
            <input type="text" class="form-control option-text-input" placeholder="Option A" required>
          </div>
          <div class="option-row">
            <input type="radio" name="correct_opt_${index}" class="option-radio" value="1" title="Mark as correct answer">
            <input type="text" class="form-control option-text-input" placeholder="Option B" required>
          </div>
          <div class="option-row">
            <input type="radio" name="correct_opt_${index}" class="option-radio" value="2" title="Mark as correct answer">
            <input type="text" class="form-control option-text-input" placeholder="Option C">
          </div>
          <div class="option-row">
            <input type="radio" name="correct_opt_${index}" class="option-radio" value="3" title="Mark as correct answer">
            <input type="text" class="form-control option-text-input" placeholder="Option D">
          </div>
        </div>
      </div>

      <div class="form-group">
        <label class="form-label">Explanation / Solution Note (Optional)</label>
        <textarea class="form-control question-explanation-input" rows="2" placeholder="Explain why the correct answer is right..."></textarea>
      </div>
    </div>
  `;
}

function addQuestion() {
  questionCount++;
  const container = document.getElementById('questionsList');
  const tempDiv = document.createElement('div');
  tempDiv.innerHTML = createQuestionHTML(questionCount);
  container.appendChild(tempDiv.firstElementChild);
  renumberQuestions();
}

function removeQuestion(index) {
  const block = document.getElementById(`questionBlock_${index}`);
  if (block) {
    block.remove();
    renumberQuestions();
  }
}

function renumberQuestions() {
  const blocks = document.querySelectorAll('.question-block');
  blocks.forEach((block, idx) => {
    const num = idx + 1;
    const badge = block.querySelector('.question-badge');
    if (badge) badge.innerText = `Question #${num}`;

    // Update radio names
    const radios = block.querySelectorAll('.option-radio');
    radios.forEach(radio => {
      radio.setAttribute('name', `correct_opt_${num}`);
    });
  });
}

document.addEventListener('DOMContentLoaded', () => {
  const addQuestionBtn = document.getElementById('addQuestionBtn');
  const quizForm = document.getElementById('quizBuilderForm');

  if (addQuestionBtn) {
    addQuestionBtn.addEventListener('click', addQuestion);
    // Add first 2 initial empty question blocks
    addQuestion();
    addQuestion();
  }

  if (quizForm) {
    quizForm.addEventListener('submit', async (e) => {
      e.preventDefault();

      const title = document.getElementById('quizTitle').value.trim();
      const description = document.getElementById('quizDescription').value.trim();
      const category = document.getElementById('quizCategory').value;
      const difficulty = document.getElementById('quizDifficulty').value;
      const timeLimit = parseInt(document.getElementById('quizTimeLimit').value) || 5;

      const questionBlocks = document.querySelectorAll('.question-block');
      if (questionBlocks.length === 0) {
        alert('Please add at least one question to your quiz.');
        return;
      }

      const questions = [];
      let hasError = false;
      let errorMessage = '';

      questionBlocks.forEach((block, qIdx) => {
        const qText = block.querySelector('.question-text-input').value.trim();
        const explanation = block.querySelector('.question-explanation-input').value.trim();
        const optionInputs = block.querySelectorAll('.option-text-input');
        const radios = block.querySelectorAll('.option-radio');

        if (!qText) {
          hasError = true;
          errorMessage = `Question #${qIdx + 1} text cannot be empty.`;
          return;
        }

        const options = [];
        let correctIndex = 0;

        optionInputs.forEach((optInput, optIdx) => {
          const val = optInput.value.trim();
          if (val) {
            options.push(val);
          }
        });

        if (options.length < 2) {
          hasError = true;
          errorMessage = `Question #${qIdx + 1} must have at least 2 filled options.`;
          return;
        }

        radios.forEach((radio, rIdx) => {
          if (radio.checked) {
            correctIndex = rIdx;
          }
        });

        if (correctIndex >= options.length) {
          correctIndex = 0;
        }

        questions.push({
          question_text: qText,
          explanation: explanation,
          options: options,
          correct_option: correctIndex
        });
      });

      if (hasError) {
        alert(errorMessage);
        return;
      }

      const payload = {
        title: title,
        description: description,
        category: category,
        difficulty: difficulty,
        time_limit: timeLimit,
        questions: questions
      };

      const submitBtn = document.getElementById('saveQuizBtn');
      submitBtn.disabled = true;
      submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Publishing Quiz...';

      try {
        const response = await fetch('/quiz/create', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-Requested-With': 'XMLHttpRequest'
          },
          body: JSON.stringify(payload)
        });

        const result = await response.json();

        if (response.ok && result.success) {
          window.location.href = result.redirect_url;
        } else {
          alert(result.error || 'Failed to create quiz. Please check all fields.');
          submitBtn.disabled = false;
          submitBtn.innerHTML = '<i class="fas fa-paper-plane"></i> Publish Quiz';
        }
      } catch (err) {
        console.error(err);
        alert('An error occurred while publishing the quiz. Please try again.');
        submitBtn.disabled = false;
        submitBtn.innerHTML = '<i class="fas fa-paper-plane"></i> Publish Quiz';
      }
    });
  }
});
