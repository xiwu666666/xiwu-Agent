<template>
  <div class="flashcard-page">
    <el-card shadow="never">
      <template #header>
        <div class="card-title">AI 复习卡片</div>
      </template>
      <div class="tip">
        基于课程资料生成问答卡。连续 6 轮「认识」才升满周期成为「已掌握」（1→2→4→7→15→30 天），
        中途「不会」会跌回第 1 周期重新累计。
      </div>

      <!-- 复习模式 -->
      <div v-if="reviewMode && currentReviewCard" class="review-box">
        <div class="review-head">
          <span class="review-progress">{{ reviewIdx + 1 }} / {{ reviewQueue.length }}</span>
          <span class="review-session">
            本轮：认识 {{ sessionStats.known }} · 模糊 {{ sessionStats.fuzzy }} · 不会 {{ sessionStats.unknown }}
          </span>
          <el-button link size="small" @click="exitReview">结束复习</el-button>
        </div>
        <div
          class="fcard review-card"
          :class="{ flipped: reviewFlipped }"
          @click="reviewFlipped = !reviewFlipped"
        >
          <div class="fcard-inner">
            <div class="face front">
              <div class="face-tag">问题</div>
              <div class="face-text">{{ currentReviewCard.question }}</div>
              <div class="review-hint">{{ reviewFlipped ? '' : '点击卡片查看答案' }}</div>
            </div>
            <div class="face back">
              <div class="face-tag">答案</div>
              <div class="face-text">{{ currentReviewCard.answer }}</div>
            </div>
          </div>
        </div>
        <div class="review-actions">
          <template v-if="reviewFlipped">
            <el-button type="danger" plain :disabled="answering" @click="answer('unknown')">
              不会
            </el-button>
            <el-button type="warning" plain :disabled="answering" @click="answer('fuzzy')">
              模糊
            </el-button>
            <el-button type="primary" :disabled="answering" @click="answer('known')">
              认识
            </el-button>
          </template>
          <p v-else class="review-tip">先回忆，再翻面对照答案打分</p>
        </div>
      </div>

      <template v-else>
        <div class="stat-bar">
          <div class="stat">
            <strong :class="{ alert: dueCards.length }">{{ dueCards.length }}</strong>
            <span>今日待复习</span>
          </div>
          <div class="stat">
            <strong>{{ masteredCount }}</strong>
            <span>已掌握</span>
          </div>
          <div class="stat">
            <strong>{{ cards.length }}</strong>
            <span>卡片总数</span>
          </div>
          <el-button
            type="primary"
            :disabled="!dueCards.length"
            class="start-btn"
            @click="startReview"
          >
            开始复习{{ dueCards.length ? `（${dueCards.length} 张）` : '' }}
          </el-button>
        </div>

        <div class="gen-bar">
          <el-select
            v-model="docId"
            placeholder="全部资料"
            clearable
            style="width: 260px"
          >
            <el-option v-for="d in docs" :key="d.id" :label="d.original_name" :value="d.id" />
          </el-select>
          <el-select v-model="count" style="width: 110px">
            <el-option :value="3" label="3 张" />
            <el-option :value="5" label="5 张" />
            <el-option :value="8" label="8 张" />
            <el-option :value="10" label="10 张" />
          </el-select>
          <el-button type="primary" :loading="generating" @click="generate">
            {{ generating ? 'AI 生成中…' : '生成卡片' }}
          </el-button>
        </div>

        <div v-loading="loading" class="cards">
          <div
            v-for="c in cards"
            :key="c.id"
            class="fcard"
            :class="{ flipped: flipped.has(c.id) }"
            @click="toggleFlip(c.id)"
          >
            <div class="fcard-inner">
              <div class="face front">
                <div class="face-top">
                  <span class="face-tag">问题</span>
                  <span class="mem-badge" :class="{ master: c.mastered, due: c.is_due }">
                    {{ boxLabel(c) }}<template v-if="dueLabel(c)"> · {{ dueLabel(c) }}</template>
                  </span>
                </div>
                <div class="dots" :class="{ master: c.mastered }">
                  <i v-for="n in 6" :key="n" :class="{ on: n <= c.box }" />
                </div>
                <div class="face-text">{{ c.question }}</div>
                <div v-if="c.document_name" class="face-src">{{ c.document_name }}</div>
              </div>
              <div class="face back">
                <div class="face-tag">答案</div>
                <div class="face-text">{{ c.answer }}</div>
                <div class="face-src">已复习 {{ c.review_count }} 次</div>
              </div>
            </div>
            <div class="fcard-ops">
              <el-button v-if="c.can_undo" link size="small" @click.stop="undo(c)">撤销打卡</el-button>
              <el-button link size="small" type="danger" @click.stop="remove(c.id)">删除</el-button>
            </div>
          </div>
          <el-empty
            v-if="!cards.length && !loading"
            class="empty"
            description="还没有卡片——选好资料后点「生成卡片」，AI 会基于课程资料出题"
          />
        </div>
      </template>
    </el-card>
  </div>
</template>

<script setup>
defineOptions({ name: 'Flashcard' })
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  listFlashcardsApi,
  generateFlashcardsApi,
  reviewFlashcardApi,
  undoFlashcardApi,
  deleteFlashcardApi,
  listKbDocumentsApi
} from '@/api/flashcard'

const loading = ref(false)
const cards = ref([])
const docs = ref([])
const docId = ref(null)
const count = ref(5)
const generating = ref(false)
const flipped = ref(new Set())

const reviewMode = ref(false)
const reviewQueue = ref([])
const reviewIdx = ref(0)
const reviewFlipped = ref(false)
const sessionStats = ref({ known: 0, fuzzy: 0, unknown: 0 })
const answering = ref(false)

const dueCards = computed(() => cards.value.filter((c) => c.is_due))
const masteredCount = computed(() => cards.value.filter((c) => c.mastered).length)
const currentReviewCard = computed(() =>
  reviewQueue.value.length
    ? cards.value.find((c) => c.id === reviewQueue.value[reviewIdx.value])
    : null
)

function boxLabel(c) {
  return c.mastered ? '已掌握' : `记忆周期 ${c.box}/6`
}

function dueLabel(c) {
  if (c.mastered) return null
  if (c.is_due) return '今日待复习'
  return `下次 ${c.due_date?.slice(5)}`
}

async function load() {
  loading.value = true
  try {
    const res = await listFlashcardsApi()
    if (res.code === 200) {
      cards.value = res.data || []
    }
  } finally {
    loading.value = false
  }
}

function toggleFlip(id) {
  const next = new Set(flipped.value)
  if (next.has(id)) next.delete(id)
  else next.add(id)
  flipped.value = next
}

async function generate() {
  generating.value = true
  try {
    const res = await generateFlashcardsApi({
      document_id: docId.value || null,
      count: count.value
    })
    if (res.code === 200) {
      ElMessage.success(`已生成 ${res.data.length} 张卡片，已进入今日复习队列`)
      await load()
    }
  } catch (error) {
    ElMessage.error(error.message || '生成失败')
  } finally {
    generating.value = false
  }
}

async function remove(id) {
  try {
    await ElMessageBox.confirm('确定删除这张卡片吗？', '删除确认', { type: 'warning' })
    const res = await deleteFlashcardApi(id)
    if (res.code === 200) {
      ElMessage.success('已删除')
      await load()
    }
  } catch (e) {
    if (e !== 'cancel' && e !== 'close') ElMessage.error(e.message || '删除失败')
  }
}

function startReview() {
  if (!dueCards.value.length) {
    ElMessage.info('今天没有待复习的卡片')
    return
  }
  reviewQueue.value = dueCards.value.map((c) => c.id)
  reviewIdx.value = 0
  reviewFlipped.value = false
  sessionStats.value = { known: 0, fuzzy: 0, unknown: 0 }
  reviewMode.value = true
}

async function answer(result) {
  const card = currentReviewCard.value
  if (!card || answering.value) return
  answering.value = true
  try {
    const res = await reviewFlashcardApi(card.id, result)
    if (res.code === 200) {
      Object.assign(card, res.data)
      sessionStats.value[result] += 1
      if (reviewIdx.value < reviewQueue.value.length - 1) {
        reviewIdx.value += 1
        reviewFlipped.value = false
      } else {
        const s = sessionStats.value
        ElMessage.success(`本轮复习完成：认识 ${s.known} · 模糊 ${s.fuzzy} · 不会 ${s.unknown}`)
        reviewMode.value = false
        await load()
      }
    }
  } catch (error) {
    ElMessage.error(error.message || '打卡失败')
  } finally {
    answering.value = false
  }
}

function exitReview() {
  reviewMode.value = false
  load()
}

async function undo(card) {
  const res = await undoFlashcardApi(card.id)
  if (res.code === 200) {
    Object.assign(card, res.data)
    ElMessage.success('已撤销最近一次复习打卡')
  }
}

onMounted(async () => {
  load()
  try {
    const res = await listKbDocumentsApi()
    if (res.code === 200) docs.value = res.data || []
  } catch {
    /* 资料列表加载失败不阻塞页面 */
  }
})
</script>

<style scoped>
.card-title {
  font-size: 16px;
  font-weight: bold;
}
.tip {
  margin: 2px 0 14px;
  color: #909399;
  font-size: 13px;
  line-height: 1.6;
}

/* 统计栏 */
.stat-bar {
  display: flex;
  align-items: center;
  gap: 28px;
  border: 1px solid #ebeef5;
  border-radius: 10px;
  padding: 12px 18px;
  margin-bottom: 14px;
  background: #fff;
}
.stat {
  display: flex;
  flex-direction: column;
  align-items: center;
}
.stat strong {
  font-size: 20px;
  color: #409eff;
}
.stat strong.alert {
  color: #e6a23c;
}
.stat span {
  font-size: 12px;
  color: #909399;
}
.start-btn {
  margin-left: auto;
}

/* 生成栏 */
.gen-bar {
  display: flex;
  gap: 10px;
  margin-bottom: 16px;
}

/* 复习模式 */
.review-box {
  border: 1px solid #ebeef5;
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 16px;
  background: #fff;
}
.review-head {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 12px;
  font-size: 13px;
  color: #909399;
}
.review-progress {
  font-weight: 600;
  color: #409eff;
}
.review-session {
  flex: 1;
}
.review-card {
  height: 240px;
}
.review-hint {
  font-size: 12px;
  color: #c0c4cc;
  text-align: center;
  margin-top: auto;
}
.review-actions {
  display: flex;
  justify-content: center;
  gap: 12px;
  margin-top: 14px;
}
.review-tip {
  color: #c0c4cc;
  font-size: 13px;
  margin: 0;
}

/* 卡片网格 */
.cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 14px;
  min-height: 160px;
}
.fcard {
  position: relative;
  height: 190px;
  perspective: 1000px;
  cursor: pointer;
}
.fcard-inner {
  position: relative;
  width: 100%;
  height: 100%;
  transition: transform 0.5s;
  transform-style: preserve-3d;
}
.fcard.flipped .fcard-inner {
  transform: rotateY(180deg);
}
.face {
  position: absolute;
  inset: 0;
  backface-visibility: hidden;
  border: 1px solid #ebeef5;
  border-radius: 12px;
  background: #fff;
  padding: 16px;
  display: flex;
  flex-direction: column;
}
.face.back {
  transform: rotateY(180deg);
  background: #ecf5ff;
  border-color: #a0cfff;
}
.face-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}
.face-tag {
  font-size: 12px;
  color: #409eff;
}
.back .face-tag {
  color: #0958d9;
}
.mem-badge {
  font-size: 11px;
  padding: 1px 8px;
  border-radius: 999px;
  background: #f5f7fa;
  color: #909399;
  white-space: nowrap;
}
.mem-badge.due {
  background: #fdf6ec;
  color: #e6a23c;
}
.mem-badge.master {
  background: #f0f9eb;
  color: #67c23a;
}
.dots {
  display: flex;
  gap: 4px;
  margin-bottom: 8px;
}
.dots i {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #e4e7ed;
}
.dots i.on {
  background: #409eff;
}
.dots.master i.on {
  background: #67c23a;
}
.face-text {
  flex: 1;
  font-size: 14px;
  line-height: 1.7;
  overflow-y: auto;
}
.face-src {
  font-size: 11px;
  color: #c0c4cc;
  margin-top: 6px;
}
.fcard-ops {
  position: absolute;
  right: 10px;
  bottom: 8px;
  z-index: 2;
  display: flex;
  gap: 4px;
  background: rgba(255, 255, 255, 0.92);
  border-radius: 6px;
  padding: 0 4px;
}
.empty {
  grid-column: 1 / -1;
}
</style>
