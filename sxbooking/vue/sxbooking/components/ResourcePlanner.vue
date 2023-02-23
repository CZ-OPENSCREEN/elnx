<template>
    <div class="wrapper">
        <div class="resource rp-header">
            <div class="resource-label">
            </div>
            <div class="event-list">
                <div v-for="i in 24" class="time-header">{{i - 1}}</div>
            </div>
        </div>
        <div v-for="r in flatRes" :key="r.id" class="resource rp-row">
            <div class="resource-label q-pa-xs">
                <span :style="{'padding-left': `${r.level}rem`}">
                    {{r.label}}
                </span>
            </div>
            <div class="event-list">
                <div
                    v-for="i in 24" class="time-placeholder"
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
                <slot
                    name="resource-intervals" :resource="r" :time-start-pos-x="timeStartPosX"
                    :time-duration-width="timeDurationWidth"
                ></slot>
            </div>
        </div>
    </div> 
</template>

<style scoped>
    .wrapper{
        width: 100%;
    }

    .resource{
        display: flex;
        width: 100%;
    }

    .resource.rp-row{
        min-height: 35px;
    }

    .resource-label{
        width: 150px;
        border-bottom: 1px solid lightgrey;
        display: flex;
        align-items: center;
    }    

    .rp-row .resource-label{
        border-bottom: 1px solid lightgrey;
        border-left: 1px solid lightgrey;
        border-right: 1px solid lightgrey;
    }

    .event-list{
        flex-grow: 1;
        position: relative;
        display: flex;
    }

    .time-header{
        width: calc(100%/24);
        text-align: center;
        border-bottom: 1px solid lightgrey;
    }

    .time-placeholder{
        height: 100%;
        width: calc(100%/24);
        transition: background .2s;
        border-right: 1px solid lightgrey;
        border-bottom: 1px solid lightgrey;
    }

    .time-placeholder:hover{
        background-color: #EEE;
    }
</style>

<script>
    import {computed, toRefs} from "vue";

    export default {
        props: ["resources"],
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

            // function parseTime(t){
            //     const [, h, m] = t.match(/(\d+):(\d+)/);
            //     return [parseInt(h), parseInt(m)];
            // }
            function timeStartPosX(h, m){
                // const [h, m] = parseTime(time);
                const hw = 100/24;
                return hw * h + (m / 60) * hw;
            }
            function timeDurationWidth(min){
                return (min / (24 * 60)) * 100;
            }

            return {
                timeStartPosX, timeDurationWidth, flatRes
            }
        }
    }    
</script>