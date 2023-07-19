<template>
    <booking-form>
        <template #bookingObject="{fields, readonly, data, errors}">
            <!-- <q-select
                v-model="bookingDevice" 
                option-value="id" use-chips multiple options-selected-class="text-accent"
                label="Devices" use-input @filter="deviceFilter" :options="deviceOptions" :readonly="Boolean(data.id)"
                :error="deviceError !== null" :error-message="deviceError"
            ></q-select> -->
            <q-select
                :model-value="deviceModelvalue(data)" @update:modelValue="updateModelValue(data, $event)"
                option-value="id" use-chips multiple options-selected-class="text-accent"
                label="Devices" use-input @filter="deviceFilter" :options="deviceOptions" :readonly="Boolean(data.id)"
                :error="deviceError(errors) !== null" :error-message="deviceError(errors)"
            ></q-select>
            <input type="hidden" v-bind="fields.device">
        </template>

        <template #afterTime="{fields, readonly, data}">
            <template v-if="['booking', 'request'].indexOf(data.type) >= 0">
                <model-autocomplete
                    :readonly="readonly" v-bind="fields.project"
                    :autocomplete-extra="{
                        serializer_params: JSON.stringify({include: ['roles']}),
                        serializer: 'sxassay.api.serializers.ProjectSerializer'
                    }"
                    :processOptions="projectSort" keep-object :option-label="selectIdLabel"
                ></model-autocomplete>
                <model-autocomplete
                    :disable="!data.project?.value" v-bind="fields.experiment"
                    :prefilter="experimentPrefilter(data)" :readonly="readonly" :option-label="selectIdLabel"
                ></model-autocomplete>
            </template>
        </template>

        <template #afterRepeat="{fields, data}">
            <div>
                <q-toggle v-bind="fields.room_restriction"></q-toggle>
                <q-input v-if="data.room_restriction" v-bind="fields.restriction_label"></q-input>
            </div>
        </template>
    </booking-form>
</template>

<script>
    import {ref, toRefs, computed} from "vue";

    import ModelAutocomplete from "/src/screenx/components/forms/ModelAutocomplete";
    import {keySort} from "/src/screenx/utils";

    import BookingForm from "./BookingForm";

    export default {
        props: ["resources", "data"],
        components: {BookingForm, ModelAutocomplete},
        setup(props){
            const {resources} = toRefs(props);

            const resMap = computed(function(){
                const res = {};
                for(const d of resources.value){
                    res[d.pk] = d;
                    if(d.children){
                        for(const ch of d.children){
                            res[ch.pk] = ch;
                        }
                    }
                }
                return res;
            });

            function deviceItem(d, g=null){
                let label = d.label;
                if(d.children){
                    label = `${label} (group)`
                }
                else if(g){
                    label = `${label} (group: ${g.label})`;
                }
                return {
                    id: d.id,
                    label,
                    pk: d.pk,
                    type: d.type,
                }
            }


            function getDeviceOptions(filter=null){
                const res = [];

                function fltr(d){
                    if(filter){
                        return d.label.toLowerCase().includes(filter.toLowerCase());
                    }
                    return true;
                }

                for(const r of resources.value){
                    if(fltr(r)){
                        res.push(deviceItem(r));
                    }
                    if(r.children){
                        for(const ch of r.children){
                            if(fltr(ch)){
                                res.push(deviceItem(ch, r));
                            }
                        }
                    }
                }
                return res;
            }
            const deviceOptions = ref(getDeviceOptions());

            function deviceFilter(val, update){
                deviceOptions.value = getDeviceOptions(val);
                update();
            }

            function projectSort(options){
                options.sort(keySort(function(opt){
                    const res = [opt.label.toLowerCase()];
                    const myId = window.USER.pk;
                    let involved = false;
                    if(opt.object){
                        for(const r of opt.object.roles){
                            if(r.user.pk == myId){
                                involved = true;
                                break;
                            }
                        }
                    }
                    res.unshift(involved ? 0 : 1);
                    return res;
                }))
                return options;
            }

            function experimentPrefilter(data){
                const proj = data.project;
                if(proj && proj.value){
                    return {project_id: proj.value};
                }
                return null;
            }


            function deviceModelvalue(data){
                const res = [];
                if(data.resource){
                    const r = data.resource;
                    delete data.resource;
                    data.device = [r];
                    return [r]
                }
                if(data.device){
                    if(data.device.constructor === Array){
                        for(const d of data.device){
                            res.push(deviceItem(resMap.value[d]))
                        }
                    }
                    else if(data.device.constructor === Number){
                        res.push(deviceItem(resMap.value[data.value.device]));
                    }
                }
                return res;
            }


            function updateModelValue(data, val){
                data.device = val.map(v=>v.pk);
            }

            function deviceError(errors){
                if(errors.device){
                    return errors.device.join("; ");
                }
                return null
            }

            function selectIdLabel({label, value}){
                return `${value ? `${value}: ` : ''}${label}`;
            }

            return {
                deviceOptions, deviceFilter, projectSort, deviceModelvalue, updateModelValue, deviceError, selectIdLabel,
                experimentPrefilter,
            }

        }
    }
</script>