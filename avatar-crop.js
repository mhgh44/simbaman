/* Simba adapter for the MIT-licensed Cropper.js, v1.7.1. */
(() => {
  function choose(onSave,onError) {
    const input=document.createElement('input');
    input.type='file';input.accept='image/jpeg,image/png,image/webp';input.hidden=true;
    document.body.append(input);
    input.addEventListener('cancel',()=>input.remove(),{once:true});
    input.addEventListener('change',async()=>{
      const file=input.files[0];input.remove();
      if(!file)return;
      if(!['image/jpeg','image/png','image/webp'].includes(file.type)||file.size>10*1024*1024) {
        onError('عکس JPG، PNG یا WebP تا ۱۰ مگابایت انتخاب کنید.');return;
      }
      const url=URL.createObjectURL(file);
      const dialog=document.createElement('dialog');
      dialog.className='avatar-crop-dialog';dialog.setAttribute('aria-labelledby','avatar-crop-title');dialog.dir='rtl';
      dialog.innerHTML='<header class="avatar-crop-header"><h2 id="avatar-crop-title">برش عکس پروفایل</h2><button type="button" class="avatar-crop-close" aria-label="بستن">'+(window.SimbaIcons?.render('x',{"size":16})||'×')+'</button></header><div class="avatar-crop-stage" tabindex="0" aria-label="محل برش عکس؛ با کلیدهای جهت‌نما هم قابل جابه‌جایی است"><img alt="عکس انتخاب‌شده"></div><div class="avatar-crop-bar"><div class="avatar-crop-sample"><span class="avatar-crop-preview"></span><span>پیش‌نمایش</span></div><div class="avatar-crop-controls" dir="ltr"><button type="button" data-zoom="minus" aria-label="کوچک‌نمایی">−</button><button type="button" data-zoom="plus" aria-label="بزرگ‌نمایی">+</button></div></div><p class="avatar-crop-help">عکس را جابه‌جا کنید یا دایره را تغییر اندازه دهید.</p><p class="avatar-crop-error" role="alert"></p><footer class="avatar-crop-footer"><button type="button" class="primary avatar-crop-save" disabled>ذخیره عکس</button><button type="button" class="avatar-crop-back">بازگشت</button></footer>';
      document.body.append(dialog);
      const img=dialog.querySelector('img'),save=dialog.querySelector('.avatar-crop-save'),err=dialog.querySelector('.avatar-crop-error');
      let cropper=null,busy=false;
      const clean=()=>{cropper?.destroy();URL.revokeObjectURL(url);dialog.remove()};
      dialog.addEventListener('close',clean,{once:true});
      dialog.addEventListener('cancel',e=>{if(busy)e.preventDefault()});
      dialog.querySelector('.avatar-crop-close').onclick=dialog.querySelector('.avatar-crop-back').onclick=()=>{if(!busy)dialog.close()};
      img.src=url;
      try {
        await img.decode();
        if(img.naturalWidth*img.naturalHeight>40000000||!img.naturalWidth||!img.naturalHeight)throw Error('ابعاد عکس بیش از حد بزرگ است.');
        dialog.showModal();
        cropper=new Cropper(img,{aspectRatio:1,viewMode:1,dragMode:'move',autoCropArea:.85,background:false,guides:false,center:false,highlight:false,cropBoxMovable:true,cropBoxResizable:true,zoomOnTouch:true,zoomOnWheel:true,preview:dialog.querySelector('.avatar-crop-preview'),ready(){save.disabled=false}});
        dialog.querySelector('[data-zoom=minus]').onclick=()=>cropper.zoom(-.1);
        dialog.querySelector('[data-zoom=plus]').onclick=()=>cropper.zoom(.1);
        dialog.querySelector('.avatar-crop-stage').addEventListener('keydown',e=>{
          const delta={ArrowLeft:[-8,0],ArrowRight:[8,0],ArrowUp:[0,-8],ArrowDown:[0,8]}[e.key];if(delta){e.preventDefault();cropper.move(...delta)}
        });
        save.onclick=async()=>{
          busy=true;save.disabled=true;save.textContent='در حال ذخیره…';err.textContent='';
          try{
            const canvas=cropper.getCroppedCanvas({width:512,height:512,fillColor:'#ffffff',imageSmoothingEnabled:true,imageSmoothingQuality:'high'});
            if(!canvas)throw Error('برش عکس آماده نیست.');
            const data=canvas.toDataURL('image/jpeg',.9).split(',')[1];
            if(!data)throw Error('ساخت عکس انجام نشد.');
            await onSave(data);busy=false;dialog.close();
          }catch(e){err.textContent=e.message||'ذخیره عکس انجام نشد.';busy=false;save.disabled=false;save.textContent='ذخیره عکس'}
        };
      }catch(e){if(dialog.open)dialog.close();else clean();onError(e.message||'عکس باز نشد.')}
    },{once:true});
    input.click();
  }
  document.addEventListener('error',e=>{if(e.target instanceof HTMLImageElement&&e.target.classList.contains('avatar-photo'))e.target.hidden=true},true);
  window.SimbaAvatarCrop={choose};
})();
