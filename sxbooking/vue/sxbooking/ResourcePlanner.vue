<template>
    <div class="wrapper">
        <div class="resource rp-header fw-500">
            <div class="resource-label bg-sx-black q-px-md">
                <q-icon name="fas fa-circle" color="accent" class="q-mr-sm"></q-icon> {{ date }}
            </div>
            <div class="event-list" v-if="!isNarrow">
                <div :key="i" v-for="i in 24" class="time-header fs-07">{{i - 1}}:00</div>
            </div>
        </div>
        <div
            v-for="r in flatRes" :key="r.id" class="resource rp-row" :class="{narrow: isNarrow}"
            :style="{height: isNarrow ? null : r.height}"
        >
            <div class="resource-label q-pl-sm fs-08 q-py-xs fw-500 bg-sx-black text-sx-white" 
                :style="{'border-left': `solid ${r.level ? 'var(--sx-blue)' : 'var(--sx-dark-gray)'} 5px`}">
                <span :style="{'padding-left': `${r.level * 0.7}rem`}" class="ellipsis">
                    {{r.label}}
                    <q-tooltip>{{r.label}}</q-tooltip>
                </span>
            </div>
            <div class="event-list">
                <template v-if="!isNarrow">
                    <div
                        v-for="i in 24" class="time-placeholder" :key="i"
                        @click="$emit(
                            'clickTime',
                            {
                                scope: {
                                    time: `${String(i - 1).padStart(2, '0')}:00`,
                                    resource: r,
                                }
                            }
                        )"
                    ></div>
                </template>
                <slot
                    name="resource-intervals-narrow" :resource="r" :time-start-pos-x="timeStartPosX"
                    :time-duration-width="timeDurationWidth" v-if="isNarrow"
                />
                <slot
                    name="resource-intervals" :resource="r" :time-start-pos-x="timeStartPosX"
                    :time-duration-width="timeDurationWidth" v-else
                />
            </div>
        </div>
    </div> 
</template>

<style scoped>
    .wrapper{
        width: 100%;
    }

    .resource{
        display: grid;
        grid-template-columns: 170px auto;
        padding-top: 1px;
        grid-gap: 1px;
        width: 100%;
        background-color: #e0e0e0;
    }

    .resource.narrow{
        background-color: #EEE;   
    }

    /*.resource.rp-row{
        min-height: 35px;
    }*/

    .resource-label{
        width: 170px;
        height: 100%;
        background-color: white;
        display: flex;
        align-items: center;
    }    

    .rp-row .resource-label{
        background-color: white;
    }

    .resource:not(.narrow) .event-list{
        display: grid;
        grid-gap: 1px;
        grid-template-columns: repeat(24, 1fr);
        position: relative;
    }

    .resource.narrow .event-list{
        overflow: hidden;
    }

    .rp-header{
        color: white;
        padding-top: 0px;
        background-color: var(--sx-black);
    }

    .time-header{
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 0.75rem 0.25rem 0.5rem 0.25rem;
    }

    .time-placeholder{
        height: 100%;
        transition: background .2s;
        background-color: white;
    }

    .time-placeholder:hover{
        background-color: #EEE;
    }
</style>

<script>
    import {computed, toRefs} from "vue";
    import {Screen} from "quasar";

    export default {
        props: ["resources", "date"],
        emits: ["clickTime"],
        setup(props){

            const {resources} = toRefs(props);

            function getRes(res, level=0){
                const ret = [];
                for(const r of res){
                    ret.push({...r, level});
                    if(r.children){
                        ret.push(...getRes(r.children, level + 1));
                    }
                }
                return ret;
            }

            const flatRes = computed(function(){
                return getRes(resources.value);
            });

            function timeStartPosX(h, m){
                // const [h, m] = parseTime(time);
                const hw = 100/24;
                return hw * h + (m / 60) * hw;
            }
            function timeDurationWidth(min){
                return (min / (24 * 60)) * 100;
            }

            const isNarrow = computed(function(){
                return Screen.lt.lg;
            });

            return {
                timeStartPosX, timeDurationWidth, flatRes, isNarrow
            }
        }
    }    
</script>