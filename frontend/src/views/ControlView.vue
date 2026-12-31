<script setup>
import { ref } from 'vue'
import { PUT } from "../request.js"
import DeviceControl from "../components/ControlComponent.vue"

const data = ref({
  device_group_id: null,
  action: null,
  params: {},
  });

async function controlDevice(){
  let url = "/api/control/" + data.value.device_group_id;
  
  var body = {
    action: data.value.action,
    params: data.value.params,
  };
  await PUT(url, body);

}

</script>

<template>
  <h1> Controls:</h1>

    <DeviceControl
    :device_group_id="data.device_group_id"
    :action="data.action"
    :params="data.params"
    @select-device-group="(device_group_id) => data.device_group_id = device_group_id" 
    @select-action="(action) => data.action = action"  
    @edit-params="(params) => data.params = params"/>

  <button @click="controlDevice">Control Device</button>
</template>
