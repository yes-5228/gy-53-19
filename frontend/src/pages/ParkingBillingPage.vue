<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { parkingApi } from "../api/parking";
import StatusBadge from "../components/StatusBadge.vue";

const spaces = ref([]);
const orders = ref([]);
const message = ref("");
const quote = ref(null);
const settlement = ref(null);
const entryForm = reactive({
  plate_number: "",
  space_code: "",
});

function toLocalISO(date) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  const hh = String(date.getHours()).padStart(2, "0");
  const mm = String(date.getMinutes()).padStart(2, "0");
  return `${y}-${m}-${d}T${hh}:${mm}`;
}

const calcForm = reactive({
  entry_time: toLocalISO(new Date(Date.now() - 90 * 60 * 1000)),
  exit_time: toLocalISO(new Date()),
});

const freeSpaces = computed(() => spaces.value.filter((space) => ["free", "reserved"].includes(space.status)));
const parkingOrders = computed(() => orders.value.filter((order) => order.status === "parking"));

async function loadData() {
  const [spaceData, orderData] = await Promise.all([parkingApi.getSpaces(), parkingApi.getOrders()]);
  spaces.value = spaceData.items;
  orders.value = orderData.items;
  if (!entryForm.space_code && freeSpaces.value[0]) entryForm.space_code = freeSpaces.value[0].code;
}

async function createEntry() {
  message.value = "";
  settlement.value = null;
  try {
    await parkingApi.entry(entryForm);
    entryForm.plate_number = "";
    await loadData();
    message.value = "入场登记成功";
  } catch (err) {
    message.value = err.message;
  }
}

async function calculate() {
  settlement.value = null;
  quote.value = await parkingApi.calculate(calcForm);
}

async function closeOrder(order) {
  settlement.value = null;
  const exitTime = toLocalISO(new Date());
  const preCalc = await parkingApi.calculate({ entry_time: order.entry_time, exit_time: exitTime });
  const result = await parkingApi.exit(order.id, { exit_time: exitTime });
  settlement.value = { ...result, preCalcAmount: preCalc.amount };
  if (result.amount === preCalc.amount) {
    message.value = `${order.plate_number} 结算成功，金额 ¥${result.amount}`;
  } else {
    message.value = `${order.plate_number} 结算异常，试算 ¥${preCalc.amount}，实收 ¥${result.amount}`;
  }
  await loadData();
}

onMounted(loadData);
</script>

<template>
  <div class="page-stack">
    <header class="page-header">
      <div>
        <h2>临时停车计费</h2>
        <p>登记入场、试算费用并完成离场结算。</p>
      </div>
    </header>

    <div class="billing-grid">
      <form class="form-panel" @submit.prevent="createEntry">
        <h3>车辆入场</h3>
        <label>车牌号<input v-model="entryForm.plate_number" required /></label>
        <label>
          车位
          <select v-model="entryForm.space_code" required>
            <option v-for="space in freeSpaces" :key="space.id" :value="space.code">{{ space.code }}</option>
          </select>
        </label>
        <button class="primary-button" type="submit">登记入场</button>
        <p v-if="message" class="hint-text">{{ message }}</p>
      </form>

      <form class="form-panel" @submit.prevent="calculate">
        <h3>费用试算</h3>
        <label>入场时间<input v-model="calcForm.entry_time" type="datetime-local" required /></label>
        <label>离场时间<input v-model="calcForm.exit_time" type="datetime-local" required /></label>
        <button class="secondary-button" type="submit">计算费用</button>
        <div v-if="quote" class="quote-panel">
          <p class="quote-text">停车 {{ quote.duration_hours }} 小时，应收 <strong>¥{{ quote.amount }}</strong></p>
          <div class="rate-info">
            <p class="rate-note">
              日间 {{ quote.day_rate }}元/小时 ({{ quote.night_end }}-{{ quote.night_start }})，
              夜间 {{ quote.night_rate }}元/小时 ({{ quote.night_start }}-{{ quote.night_end }})
            </p>
            <p class="rate-note">含免费 {{ quote.free_minutes }} 分钟</p>
          </div>
          <div v-if="quote.daily_details && quote.daily_details.length > 0" class="daily-breakdown">
            <div v-for="day in quote.daily_details" :key="day.date" class="daily-row">
              <span class="daily-date">{{ day.date }}</span>
              <span class="daily-items">
                <span v-if="day.day_hours > 0">白天 {{ day.day_hours }}h = ¥{{ day.day_amount }}</span>
                <span v-if="day.day_hours > 0 && day.night_hours > 0"> / </span>
                <span v-if="day.night_hours > 0">夜间 {{ day.night_hours }}h = ¥{{ day.night_amount }}</span>
              </span>
              <span class="daily-total">¥{{ day.day_total }}<span v-if="day.capped" class="cap-tag">封顶</span></span>
            </div>
          </div>
        </div>
      </form>
    </div>

    <section v-if="settlement" class="settlement-section">
      <h3>结算明细</h3>
      <div class="settlement-detail">
        <div class="settlement-row settlement-total">
          <span>应收金额</span>
          <strong>¥{{ settlement.amount }}</strong>
        </div>
        <div class="settlement-row">
          <span>停车时长</span>
          <span>{{ settlement.duration_hours }} 小时</span>
        </div>
        <div class="settlement-row">
          <span>费率说明</span>
          <span>日间 {{ settlement.day_rate }}元/h ({{ settlement.night_end }}-{{ settlement.night_start }}) / 夜间 {{ settlement.night_rate }}元/h ({{ settlement.night_start }}-{{ settlement.night_end }})</span>
        </div>
        <div class="settlement-row">
          <span>免费时长</span>
          <span>{{ settlement.free_minutes }} 分钟</span>
        </div>

        <div v-if="settlement.daily_details && settlement.daily_details.length > 0" class="daily-settlement">
          <div class="daily-header">
            <span>日期</span>
            <span>明细</span>
            <span>当日合计</span>
          </div>
          <div v-for="day in settlement.daily_details" :key="day.date" class="daily-row-settle">
            <span class="daily-date">{{ day.date }}</span>
            <span class="daily-items">
              <span v-if="day.day_hours > 0">白天 {{ day.day_hours }}小时 × {{ settlement.day_rate }}元 = ¥{{ day.day_amount }}</span>
              <span v-if="day.day_hours > 0 && day.night_hours > 0"><br /></span>
              <span v-if="day.night_hours > 0">夜间 {{ day.night_hours }}小时 × {{ settlement.night_rate }}元 = ¥{{ day.night_amount }}</span>
            </span>
            <span class="daily-total-settle">
              ¥{{ day.day_total }}
              <span v-if="day.capped" class="cap-tag">已封顶¥{{ settlement.day_rate > settlement.night_rate ? 80 : 80 }}/日</span>
            </span>
          </div>
        </div>

        <div class="settlement-row settlement-sum">
          <span>各日合计</span>
          <span>
            白天共 {{ settlement.day_hours }} 小时 ¥{{ settlement.day_amount }} + 夜间共 {{ settlement.night_hours }} 小时 ¥{{ settlement.night_amount }} = ¥{{ settlement.amount }}
          </span>
        </div>

        <div class="settlement-row" :class="{ 'verify-pass': settlement.amount === settlement.preCalcAmount, 'verify-fail': settlement.amount !== settlement.preCalcAmount }">
          <span>金额核验</span>
          <span>{{ settlement.amount === settlement.preCalcAmount ? '试算与结算一致 ✓' : '不一致 ✗' }}</span>
        </div>
      </div>
    </section>

    <section class="table-section">
      <h3>在场车辆</h3>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>订单</th>
              <th>车牌</th>
              <th>车位</th>
              <th>入场时间</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="order in parkingOrders" :key="order.id">
              <td>#{{ order.id }}</td>
              <td>{{ order.plate_number }}</td>
              <td>{{ order.space_code }}</td>
              <td>{{ order.entry_time }}</td>
              <td><StatusBadge :status="order.status" /></td>
              <td><button class="small-button" type="button" @click="closeOrder(order)">离场结算</button></td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>
