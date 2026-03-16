<template>
  <div class="h-screen w-screen overflow-hidden">
    <router-view />
  </div>
</template>

<script setup lang="ts">
</script>

<style>
/* 避免有残余边距 */
html, body, #app {
  height: 100%;
  margin: 0;
  padding: 0;
}
</style>
