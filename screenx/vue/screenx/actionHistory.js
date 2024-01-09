import {ref, computed} from "vue";


export default class ActionHistory{
    constructor(){
        this.history = ref([]);
        this.historyIdx = ref(0);
    }

    undo(){
        this.historyIdx.value--;
        const actions = this.history.value[this.historyIdx.value];
        for(const action of actions){
            this[`${action.action}Undo`](action)
        }
    }

    redo(){
        this.historyIdx.value++;
        const actions = this.history.value[this.historyIdx.value - 1];
        for(const action of actions){
            this[`${action.action}Redo`](action)
        }
    }

    historyAdd(actions){
        const as = new Set();
        for(const {action} of actions){
            if(!as.has(action)){
                as.add(action)
                if(!this[`${action}Undo`]){
                    console.warn(`History action '${action}' not implemented`);
                }
            }
        }
        if(this.historyIdx.value < this.history.value.length){
            this.history.value.splice(this.historyIdx.value);
        }
        this.history.value.push(actions);
        if(this.history.value.length > 10){
            this.history.value.shift();
        }
        this.historyIdx.value = this.history.value.length;
    }

    get attributes(){
        return {
            history: this.history,
            historyIdx: this.historyIdx,
            historyAdd: (actions)=>{
                this.historyAdd(actions);
            },
            undo: ()=>this.undo(),
            redo: ()=>this.redo(),
            stepsForward: computed(()=>{
                return this.history.value.length - this.historyIdx.value;
            })  

        }
    }
}
