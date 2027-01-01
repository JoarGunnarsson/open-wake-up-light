

<script setup>
import { ref, watch } from 'vue'
import { GET } from "../request.js"

const props = defineProps(["device_group_id", "action", "params", "minutes_before"]);
const emit = defineEmits(['select-device-group', 'select-action', 'edit-params', 'edit-minutes_before']);

const deviceGroups = ref(null);
const possibleActions = ref(["state", "brightness", "gradual_brightness"]);
const selectedDeviceGroupId = ref(null);
const selectedAction = ref(null);
const configuredDeviceIds = ref([]);


if (props.device_group_id){
  selectedDeviceGroupId.value = props.device_group_id;
}

if (props.action){
  selectedAction.value = props.action;
}
else{
  selectedAction.value = possibleActions.value[0];

}

const params = ref({});
if (props.params){
  params.value = props.params;
}

const minutes_before = ref(0);
if (props.minutes_before){
  minutes_before.value = props.minutes_before;
}

async function getDeviceGroups(){
  deviceGroups.value = await GET("/api/device_groups");
  configuredDeviceIds.value =  Object.keys(deviceGroups.value);
  configuredDeviceIds.value.sort(
    (a, b) => {
      if (deviceGroups.value[a].name > deviceGroups.value[b].name){
        return 1;
      }
      else if (deviceGroups.value[a].name < deviceGroups.value[b].name){
        return -1;
      }
      return 0;
    }
  )
  if (selectedDeviceGroupId.value == null && configuredDeviceIds.value.length > 0){
    selectedDeviceGroupId.value = configuredDeviceIds.value[0];
  }
}

getDeviceGroups();


function emitDefaults(){
  emit('select-device-group', selectedDeviceGroupId);
  emit('select-action', selectedAction);
  emit('edit-params', params);
  emit('edit-minutes_before', minutes_before);
}

emitDefaults()

watch(selectedAction, (newAction) => {
  switch (newAction){
    case 'state':
      params.value = {
        state: "ON"
      };
      break

    case 'brightness':
      params.value = {
        brightness: 254
      };
      break

    case 'gradual_brightness':
      params.value = {
        start_brightness: 0,
        stop_brightness: 254
      };
      break
  }
  emit('edit-params', params);

}, {immediate: true});

</script>

<template>
  <div>
    <div class="button_description">Device Group:</div>
    <select v-model="selectedDeviceGroupId" @change="$emit('select-device-group', selectedDeviceGroupId)">
      <option v-for="deviceGroupId in configuredDeviceIds" :key="deviceGroupId" :value="deviceGroupId">{{deviceGroups[deviceGroupId].name}}</option>
    </select>
  </div>
  <div>
    <div class="button_description">Action:</div>
    <select class="actionSelection" v-model="selectedAction" @change="$emit('select-action', selectedAction)">
      <option v-for="action in possibleActions" :key="action">{{action}}</option>
    </select>
  </div>

  <div v-if="selectedAction=='state'">
    <div class="button_description">Power State:</div>
    <select v-model="params.state">
      <option>ON</option>
      <option>OFF</option>
      <option>TOGGLE</option>
    </select>
  </div>

  <div v-else-if="selectedAction=='brightness'">
    <div class="button_description">Brightness:</div><input v-model="params.brightness" type="number"/>
  </div>

  <div v-else-if="selectedAction=='gradual_brightness'">
    <div>
      <div class="button_description">Start brightness:</div> <input v-model="params.start_brightness" type="number"/>
    </div>
    <div>
      <div class="button_description">Stop brightness:</div> <input v-model="params.stop_brightness" type="number"/>
    </div>
    <div>
      <div class="button_description">Minutes before:</div>
      <input type="number" v-model="minutes_before" @change="$emit('edit-minutes_before', minutes_before)">
    </div>
  </div>
</template>