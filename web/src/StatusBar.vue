<template>
  <div class="status-bar" :class="{ light }" aria-hidden="true">
    <span class="time">9:41</span>
    <span class="system-icons">
      <span class="signal"><i></i><i></i><i></i><i></i></span>
      <span class="battery"></span>
    </span>
  </div>
</template>

<script setup>
defineProps({ light: Boolean })
</script>

<style scoped>
.status-bar {
  display: flex;
  height: 24px;
  flex: 0 0 24px;
  align-items: center;
  justify-content: space-between;
  padding: 0 18px;
  color: #17263f;
  font-size: 15px;
  font-weight: 700;
  line-height: 1;
}

.status-bar.light { color: #fff; }
.system-icons { display: flex; align-items: center; gap: 5px; }
.signal { display: flex; height: 12px; align-items: flex-end; gap: 1.5px; }
.signal i { width: 3px; border-radius: 2px; background: currentColor; }
.signal i:nth-child(1) { height: 4px; }
.signal i:nth-child(2) { height: 6px; }
.signal i:nth-child(3) { height: 9px; }
.signal i:nth-child(4) { height: 12px; }
.battery {
  position: relative;
  width: 18px;
  height: 10px;
  border: 1.5px solid currentColor;
  border-radius: 3px;
}
.battery::before {
  position: absolute;
  inset: 2px 3px 2px 2px;
  border-radius: 1px;
  background: currentColor;
  content: '';
}
.battery::after {
  position: absolute;
  top: 2px;
  right: -3.5px;
  width: 2px;
  height: 4px;
  border-radius: 0 2px 2px 0;
  background: currentColor;
  content: '';
}
</style>
