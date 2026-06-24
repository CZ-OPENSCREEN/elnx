<template>
    <q-card>
        <slot name="header"></slot>
        <q-card-section>
            <div>
                TeX cheat sheet available
                <a href="https://docs.moodle.org/403/en/Using_TeX_Notation#Symbols">
                here <q-icon name="fa fa-external-link"></q-icon>
            </a>
            </div>
            <div>
                <q-btn v-for="b in buttons" :key="b.value" :label="b.label" @click="insertBtn(b)" flat dense>
                    <q-tooltip v-if="b.tooltip">{{b.tooltip}}</q-tooltip>
                </q-btn>
            </div>
            <q-input label="TeX code" v-model="input" @update:model-value="input2src" ref="texInput"></q-input>
        </q-card-section>
        <q-card-section>
            <div>Preview result</div>
            <img :src="texSrc" v-if="texSrc !== null">
        </q-card-section>
        <q-card-actions align=right>
            <q-btn :label="value ? 'Update' : 'Insert'" color="primary" @click="insert"></q-btn>
        </q-card-actions>
    </q-card>
</template>

<script>
    import {ref, nextTick, toRefs} from "vue";
    import {debounce} from "quasar";
    import {urls} from "@screenx/core/utils.js";

    export default {
        emits: ["insertTex"],
        props: {
            value: {
                type: String,
                default: "",
            }
        },
        setup(props, {emit}){
            const {value} = toRefs(props);
            const input = ref(value.value);
            const texSrc = ref(null);

            async function input2src(tex){
                if(tex){
                    return (await urls("notebook:render-tex", ["0000"])).replace("0000", btoa(tex))
                }
                return null;
            }

            if(input.value){
                input2src().then(v=>{
                    texSrc.value = v    
                });
            }

            async function insert(){
                const tex = input.value
                emit('insertTex', tex, await input2src(tex));

            }

            const buttons = [
                {
                    label: "X³",
                    tooltip: "Superscript",
                    value: "^{}",
                    caret: 2,
                },
                {
                    label: "Xⱼ",
                    tooltip: "Subscript",
                    value: "_{}",
                    caret: 2,
                },
                {
                    label: "¾",
                    tooltip: "Fraction",
                    value: "\\frac{}{}",
                    caret: 6,
                    caretAlt: 8, 
                },
                {
                    label: "√",
                    tooltip: "Square root",
                    value: "\\sqrt{}",
                    caret: 6,
                },
                {
                    label: "∛",
                    tooltip: "Cube root",
                    value: "\\sqrt[3]{}",
                    caret: 9,
                },
                {
                    label: "∑",
                    tooltip: "Sum",
                    value: "\\sum{}",
                    caret: 5,
                },
                {
                    label: "∫",
                    tooltip: "Integral",
                    value: "\\int",
                    caret: null,
                },

                
            ];

            const texInput = ref(null);

            const input2srcDB = debounce(async function(){
                texSrc.value = await input2src();
            }, 500);

            async function insertBtn(b){
                const el = texInput.value.nativeEl;
                const ss = el.selectionStart, se = el.selectionEnd;

                const sel = input.value.substring(ss, se);
                const sb = input.value.slice(0, ss);
                const sa = input.value.slice(se);
                let ins;
                if(b.caret){
                    ins = `${b.value.substring(0, b.caret)}${sel}${b.value.substring(b.caret)}`
                }
                else{
                    ins = b.value;
                }
                // const ins = b.value
                // input.value.splice(ss, se - ss);
                input.value = `${sb}${ins}${sa}`;
                // texInput.value.focus();
                let cpos = sb.length;
                if(b.caret){
                    if(sel){
                        if(b.caretAlt){
                            cpos += sel.length + b.caretAlt;
                        }
                        else{
                            cpos += ins.length;
                        }
                    }
                    else{
                        cpos += b.caret;
                    }
                }
                else{
                    cpos += ins.length;
                }
                console.log(cpos, ins);
                el.focus();
                await nextTick();
                el.setSelectionRange(cpos, cpos);
                input2srcDB();
            }

            return {
                input, texSrc, insert, input2src: input2srcDB,
                buttons, insertBtn, texInput
            };
        }
    }
</script>
