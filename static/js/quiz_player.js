// Interactive Quiz Player

class QuizPlayer {
  constructor(quizId, totalTimeMinutes) {
    this.quizId = quizId;
    this.totalTimeMinutes = totalTimeMinutes;
    this.questions = [];
    this.currentIndex = 0;
    this.userAnswers = {}; // { questionId: optionId }
    this.timeRemainingSeconds = totalTimeMinutes > 0 ? totalTimeMinutes * 60 : null;
    this.startTime = Date.now();
    this.timerInterval = null;
    this.isSubmitting = false;

    this.init();
  }

  async init() {
    try {
      const response = await fetch(`/api/quiz/${this.quizId}`);
      const data = await response.json();
      this.questions = data.questions;

      this.renderQuestionPalette();
      this.renderCurrentQuestion();
      this.updateProgress();

      if (this.timeRemainingSeconds !== null) {
        this.startTimer();
      } else {
        const timerEl = document.getElementById('quizTimer');
        if (timerEl) timerEl.innerText = '∞ Unlimited';
      }

      this.bindEvents();
    } catch (err) {
      console.error('Failed to load quiz data:', err);
      alert('Could not load quiz questions. Please refresh the page.');
    }
  }

  bindEvents() {
    const prevBtn = document.getElementById('prevQuestionBtn');
    const nextBtn = document.getElementById('nextQuestionBtn');
    const submitBtn = document.getElementById('submitQuizBtn');

    if (prevBtn) {
      prevBtn.addEventListener('click', () => {
        if (this.currentIndex > 0) {
          this.currentIndex--;
          this.renderCurrentQuestion();
        }
      });
    }

    if (nextBtn) {
      nextBtn.addEventListener('click', () => {
        if (this.currentIndex < this.questions.length - 1) {
          this.currentIndex++;
          this.renderCurrentQuestion();
        }
      });
    }

    if (submitBtn) {
      submitBtn.addEventListener('click', () => this.confirmAndSubmit());
    }
  }

  startTimer() {
    const timerDisplay = document.getElementById('quizTimer');
    const timerBox = document.getElementById('timerBox');

    const updateTimer = () => {
      if (this.timeRemainingSeconds <= 0) {
        clearInterval(this.timerInterval);
        alert('Time is up! Submitting your quiz now.');
        this.submitQuiz();
        return;
      }

      const minutes = Math.floor(this.timeRemainingSeconds / 60);
      const seconds = this.timeRemainingSeconds % 60;
      timerDisplay.innerText = `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;

      if (this.timeRemainingSeconds <= 60 && timerBox) {
        timerBox.classList.add('warning');
      }

      this.timeRemainingSeconds--;
    };

    updateTimer();
    this.timerInterval = setInterval(updateTimer, 1000);
  }

  renderQuestionPalette() {
    const paletteContainer = document.getElementById('questionPalette');
    if (!paletteContainer) return;

    paletteContainer.innerHTML = '';
    this.questions.forEach((q, idx) => {
      const item = document.createElement('button');
      item.type = 'button';
      item.className = `palette-item ${idx === this.currentIndex ? 'active' : ''}`;
      item.id = `palette_item_${idx}`;
      item.innerText = idx + 1;
      item.addEventListener('click', () => {
        this.currentIndex = idx;
        this.renderCurrentQuestion();
      });
      paletteContainer.appendChild(item);
    });
  }

  renderCurrentQuestion() {
    if (!this.questions.length) return;
    const currentQ = this.questions[this.currentIndex];

    // Update index labels
    const qCounter = document.getElementById('questionCounter');
    if (qCounter) {
      qCounter.innerText = `Question ${this.currentIndex + 1} of ${this.questions.length}`;
    }

    const qText = document.getElementById('questionText');
    if (qText) {
      qText.innerText = currentQ.text;
    }

    // Render options
    const optionsContainer = document.getElementById('optionsContainer');
    if (optionsContainer) {
      optionsContainer.innerHTML = '';
      const letters = ['A', 'B', 'C', 'D', 'E', 'F'];

      currentQ.options.forEach((opt, idx) => {
        const isSelected = this.userAnswers[currentQ.id] === opt.id;
        const optLabel = document.createElement('label');
        optLabel.className = `option-card-label ${isSelected ? 'selected' : ''}`;
        optLabel.innerHTML = `
          <div class="option-letter-badge">${letters[idx] || (idx + 1)}</div>
          <span>${opt.text}</span>
          <input type="radio" name="current_question_option" value="${opt.id}" style="display:none;" ${isSelected ? 'checked' : ''}>
        `;

        optLabel.addEventListener('click', () => {
          this.selectOption(currentQ.id, opt.id);
        });

        optionsContainer.appendChild(optLabel);
      });
    }

    // Update Nav Buttons
    const prevBtn = document.getElementById('prevQuestionBtn');
    const nextBtn = document.getElementById('nextQuestionBtn');
    const submitBtn = document.getElementById('submitQuizBtn');

    if (prevBtn) {
      prevBtn.style.display = this.currentIndex > 0 ? 'inline-flex' : 'none';
    }

    if (nextBtn) {
      nextBtn.style.display = this.currentIndex < this.questions.length - 1 ? 'inline-flex' : 'none';
    }

    if (submitBtn) {
      submitBtn.style.display = this.currentIndex === this.questions.length - 1 ? 'inline-flex' : 'none';
    }

    // Update Palette highlights
    this.updatePaletteState();
  }

  selectOption(questionId, optionId) {
    this.userAnswers[questionId] = optionId;
    this.renderCurrentQuestion();
    this.updateProgress();
    this.updatePaletteState();
  }

  updateProgress() {
    const answeredCount = Object.keys(this.userAnswers).length;
    const totalCount = this.questions.length;
    const percent = totalCount > 0 ? (answeredCount / totalCount) * 100 : 0;

    const fill = document.getElementById('progressBarFill');
    if (fill) {
      fill.style.width = `${percent}%`;
    }

    const answeredText = document.getElementById('answeredCountText');
    if (answeredText) {
      answeredText.innerText = `${answeredCount}/${totalCount} answered`;
    }
  }

  updatePaletteState() {
    this.questions.forEach((q, idx) => {
      const item = document.getElementById(`palette_item_${idx}`);
      if (item) {
        item.classList.remove('active', 'answered');
        if (idx === this.currentIndex) {
          item.classList.add('active');
        } else if (this.userAnswers[q.id] !== undefined) {
          item.classList.add('answered');
        }
      }
    });
  }

  confirmAndSubmit() {
    const answeredCount = Object.keys(this.userAnswers).length;
    const totalCount = this.questions.length;

    if (answeredCount < totalCount) {
      const confirmSubmit = confirm(
        `You have answered ${answeredCount} of ${totalCount} questions. Are you sure you want to submit?`
      );
      if (!confirmSubmit) return;
    }

    this.submitQuiz();
  }

  async submitQuiz() {
    if (this.isSubmitting) return;
    this.isSubmitting = true;

    if (this.timerInterval) clearInterval(this.timerInterval);

    const timeTakenSeconds = Math.round((Date.now() - this.startTime) / 1000);
    const submitBtn = document.getElementById('submitQuizBtn');
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Calculating Results...';
    }

    try {
      const response = await fetch(`/quiz/${this.quizId}/submit`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Requested-With': 'XMLHttpRequest'
        },
        body: JSON.stringify({
          answers: this.userAnswers,
          time_taken: timeTakenSeconds
        })
      });

      const result = await response.json();
      if (result.success && result.redirect_url) {
        window.location.href = result.redirect_url;
      } else {
        alert('Failed to submit results. Please try again.');
        if (submitBtn) submitBtn.disabled = false;
        this.isSubmitting = false;
      }
    } catch (err) {
      console.error('Submit error:', err);
      alert('Network error while submitting quiz.');
      if (submitBtn) submitBtn.disabled = false;
      this.isSubmitting = false;
    }
  }
}

// Auto-initialize QuizPlayer when container is present
document.addEventListener('DOMContentLoaded', () => {
  const container = document.getElementById('quizPlayerContainer');
  if (container) {
    const quizId = parseInt(container.getAttribute('data-quiz-id'), 10);
    const timeLimit = parseInt(container.getAttribute('data-time-limit') || '0', 10);
    if (!isNaN(quizId)) {
      window.quizPlayerInstance = new QuizPlayer(quizId, timeLimit);
    }
  }
});
