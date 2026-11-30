subroutine BerthingSimulation(Obj, Totalcollision_value, dim, XX, step_max, PointNum);
    implicit none
    integer, intent(in) :: dim, step_max, PointNum;
    double precision, intent(in) :: XX(dim);
    double precision, intent(out) :: Obj, Totalcollision_value;
    ! variables
    integer :: i, j, k, kk
    integer :: Ndiv, nt, ni;
    integer, parameter :: point_of_collision = 13
    double precision :: xsave(step_max+1,6), X(6);
    double precision :: delta_rudder(PointNum), n_prop(PointNum), n_bow(PointNum), n_stern(PointNum);
    double precision :: tf, dtf, Obj_final_cond;
    double precision :: time(step_max+1), dxdt(6);
    double precision :: scale, lpp, breadth, draft, LL, alfa, Y_wall, XPos, YPos , psi, U_ship;
    double precision :: xp(point_of_collision), yp(point_of_collision)
    DOUBLE PRECISION :: DiffY(point_of_collision),collision_value(point_of_collision)
    double precision :: argument_angle(point_of_collision), semi_major_axis, semi_minor_axis
    DOUBLE PRECISION :: x_psizero(point_of_collision), y_psizero(point_of_collision)
    double precision :: penetration_value(point_of_collision,Num_land_max)
    double precision :: Xdeviation(6), TotalDeviation;
    double precision :: tfsRatio, ts, ti;
    double precision :: xf_corrected(6),xf_weighted(6), xf_tol_weighted(6);
    double precision :: Obj_waypoint, dist_waypoint(num_waypoint), dist_waypointall(step_max+1)

    double precision :: k1(6), k2(6), k3(6), k4(6)
    double precision :: pp(24), pp_scaled(24), mmg_params(69)
    character(*), parameter :: pp_csv         = 'inputfile\principal_particulars_EssoOsaka3m.csv'
    character(*), parameter :: mmg_params_csv = 'inputfile\MMG_params_EssoOsaka3m.csv'
    character(32) :: GOMI
    
    double precision :: XX2(dim)

    logical :: logical_penetration(point_of_collision,Num_land_max)
    !
    !! input parameters from files
    ! pp
    open(20, file = pp_csv, action='read', status='old')
    read(20,'()') 
    do i = 1, 24
        read(20,*) GOMI, pp(i)
    enddo
    close(20)
    ! mmg params
    open(21, file = mmg_params_csv, action='read', status='old')
    read(21,'()') 
    do i = 1, 69
        read(21,*) GOMI, mmg_params(i)
    enddo
    close(21)
    !  Principal Particulars
    !!!!! this code use model test result to substitute real scale values.
    !! scale setting
    scale = 103.80d0/3.0d0 ! =34.6
    pp_scaled(:)  = pp(:)
    pp_scaled(1)  = pp(1)  * scale ! lpp
    pp_scaled(2)  = pp(2)  * scale ! breadth
    pp_scaled(3)  = pp(3)  * scale ! draft
    pp_scaled(6)  = pp(6)  * scale ! dia_prop
    pp_scaled(8)  = pp(8)  * scale**2.0d0 ! area_rudder
    pp_scaled(10) = pp(10) * scale ! x_pos_rudder  
    pp_scaled(11) = pp(11) * scale ! D_bthrust
    pp_scaled(12) = pp(12) * scale ! D_sthrust
    pp_scaled(13) = pp(13) * scale ! x_bowthrust_loc
    pp_scaled(14) = pp(14) * scale ! x_stnthrust_loc
    pp_scaled(16) = pp(16) * scale**2.0d0 ! area_projected_trans
    pp_scaled(17) = pp(17) * scale**2.0d0 ! area_projected_lateral
    pp_scaled(18) = pp(18) * scale**2.0d0 ! AOD
    pp_scaled(19) = pp(19) * scale ! LCW
    pp_scaled(20) = pp(20) * scale ! LCBR
    pp_scaled(21) = pp(21) * scale ! HBR
    pp_scaled(22) = pp(22) * scale ! HC
    lpp     = pp_scaled(1)
    breadth = pp_scaled(2)
    draft   = pp_scaled(3)
    
    !!! debug !!!
    open(99, file = 'XXopt.csv', status = 'old', action = 'read')
    read(99, '()')
    do i = 1, dim
        read(99,*) XX2(i)
    enddo
    close(99)

    !   Dimentionalization of final time and control input
    tf = tmin + (tmax - tmin) * (XX2(1) + 1.0d0) * 0.5d0;

    delta_rudder(1:PointNum) = rudmax  * XX2(2: PointNum + 1);
    n_prop  (1:PointNum) = propmax * XX2(PointNum + 2: 2 * PointNum + 1);
    if(IBowThruster == 1)then;
        n_bow (1:PointNum) = bthrustermax * XX2(2 * PointNum + 2: 3 * PointNum + 1);
    else
            n_bow (1:PointNum) = 0.0d0;
    end if;
    if(ISternThruster == 1)then;
        n_stern (1:PointNum) = sthrustermax * XX2(3 * PointNum + 2: 4 * PointNum + 1);
    else
            n_stern (1:PointNum) = 0.0d0;

    end if;

    !   restrict prop. rev.  swithiching
    ts = tsmin + (tsmax - tsmin) * (XX(dim) + 1.0d0) * 0.5d0;
    tfsRatio=ts;
    if(tfsRatio>1.0d0)tfsRatio=1.01d0;
    if(IRPS_Switching == 1) then
        do i=1,PointNum
            ti=dble(i)/dble(PointNum);
            if(ti<tfsRatio)then;
                n_prop(i)= abs(n_prop(i));
            else;
                n_prop(i)=-abs(n_prop(i));
            end if;
        end do;
    endif
    !
    Ndiv= int( dtc / dts );
    nt  = int( tf / dts );
    dtf = tf - dble( nt ) * dts;
    !                             <= insert here
    time(1)=0.0d0;
    !----------
    xsave(:, :) = 0.0d0;
    xsave(1, :) = Xint(:);
    ! Initialization
    collision_value = 0.0d0;
    Totaldeviation = 0.0d0;
    !
    do i = 1, step_max;
        X = xsave(i, :);
        ni=int((i-1)/Ndiv)+1;
        if(i<=nt)then
        ! Runge-Kutta method
            call MMG_LowSpeed_model_vector_input(k1, X,                    delta_rudder(ni), n_prop(ni), n_bow(ni), n_stern(ni), Wind_Direction, AVG_Wind_Velocity, pp_scaled, mmg_params)
            call MMG_LowSpeed_model_vector_input(k2, X + 0.5d0 * k1 * dts, delta_rudder(ni), n_prop(ni), n_bow(ni), n_stern(ni), Wind_Direction, AVG_Wind_Velocity, pp_scaled, mmg_params)
            call MMG_LowSpeed_model_vector_input(k3, X + 0.5d0 * k2 * dts, delta_rudder(ni), n_prop(ni), n_bow(ni), n_stern(ni), Wind_Direction, AVG_Wind_Velocity, pp_scaled, mmg_params)
            call MMG_LowSpeed_model_vector_input(k4, X + 1.0d0 * k3 * dts, delta_rudder(ni), n_prop(ni), n_bow(ni), n_stern(ni), Wind_Direction, AVG_Wind_Velocity, pp_scaled, mmg_params)
            dxdt = (1.0d0 * k1 + 2.0d0 * k2 + 2.0d0 * k3 + 1.0d0 * k4) / 6.0d0
            time(i + 1) = dble(i - 1) * dts + dtf;
            xsave(i + 1, :) = xsave(i, :) + dxdt * dtf;
        else if(i==nt+1)then
            call MMG_LowSpeed_model_vector_input(dxdt, X,                  delta_rudder(ni), n_prop(ni), n_bow(ni), n_stern(ni), Wind_Direction, AVG_Wind_Velocity, pp_scaled, mmg_params)
            time(i + 1) = dble(i - 1) * dts + dtf;
            xsave(i + 1, :) = xsave(i, :) + dxdt * dtf;
        else ! when exit the loop, i will be add +1
            exit
        endif
            
            ! if(i<=nt)then
        !     !    Runge-Kutta method 
        !     call rk4_mmg(dxdt,dts,MMG_LowSpeed_model, X, &
        !     &            delta_rudder(ni), n_prop(ni), n_bow(ni), n_stern(ni), Wind_Direction, AVG_Wind_Velocity);

        !     !    Update time and state variables
        !     time(i+1) = dble(i) * dts;
        !     xsave(i+1,:) = xsave(i, :) + dxdt * dts;
        ! else if(i==nt+1)then
        !     ! Euler method    
        !     call MMG_LowSpeed_model(dxdt, X, &
        !     &                       delta_rudder(ni), n_prop(ni), n_bow(ni), n_stern(ni), Wind_Direction, AVG_Wind_Velocity);
        !     !    Update time and state variables
        !     time(i + 1) = dble(i - 1) * dts + dtf;
        !     xsave(i + 1, :) = xsave(i, :) + dxdt * dtf;
        ! else  ! when exit the loop, i will be add +1
        !     exit
        ! end if
        !!!! collision detection for teardrop ellipse
            call collision_detecton_points(xp, yp, lpp, breadth,& 
            & xsave(i+1,1), xsave(i+1,2), xsave(i+1,3), xsave(i+1,4), xsave(i+1,5),&
            & point_of_collision, &
            & longi_margin_max_long, longi_margin_max_short, longi_margin_min, &
            & width_margin_max,  width_margin_min, &
            & upper_lim_speed_margin, lower_lim_speed_margin)
        !
        !    Calculate the error between final point and enstateneous point. 
        do j = 1, 6;
            if(j==1.or.j==3)then
                Xdeviation(j) = (Xfin(j) - xsave(i + 1,j))/wl;
            elseif(j==2.or.j==4)then
                Xdeviation(j) = (Xfin(j) - xsave(i + 1,j))/wU;
            elseif(j==5)then
                Xdeviation(j) =abs(atan2(sin(Xfin(j)-xsave(i + 1,j)), cos(Xfin(j) - xsave(i + 1,j))))  *wpsi
            elseif(j==6)then
                Xdeviation(j) = (Xfin(j) - xsave(i + 1,j))*wl/wU;
                endif
        end do;
        !
        !    Calculate the exceedance value from boundary
        if(i <= nt)then !
            TotalDeviation = TotalDeviation + dot_product(Xdeviation, Xdeviation) * dts;
        else if (i == nt + 1)then
            TotalDeviation = TotalDeviation + dot_product(Xdeviation, Xdeviation) * dtf;
        end if;
        !! collision computation
        if(format_berth==0)then
            !
            !    Calculate the exceedance value from boundary
            DiffY = Y_wall - yp
            if(i<=nt)then 
                collision_value = collision_value(:) - min(DiffY(:), 0.0d0) * dts
            else if(i==nt+1)then
                collision_value = collision_value(:) - min(DiffY(:), 0.0d0) * dtf
            end if;
        elseif(format_berth==1 .or. format_berth==2)then        
            ! calculate collision betweeen ship and realistic berth
            do k=1,point_of_collision
                call Cal_Pen_to_Berth( logical_penetration(k,:), penetration_value(k,:), &
                & Num_land, Num_point_in_land, x_land, y_land, xp(k), yp(k), Num_land_max, land_point_max)
            end do
            !
            if(i<=nt)then 
                collision_value(1:point_of_collision) = collision_value(1:point_of_collision) &
                &                                        + sum(penetration_value,dim=2)* dts
            else if(i==nt+1)then
                collision_value(1:point_of_collision) = collision_value(1:point_of_collision) & 
                &                                        + sum(penetration_value,dim=2)* dtf
            end if;
        endif
    end do

    Totalcollision_value = sum(abs(collision_value(1:point_of_collision)))
    
    if ( i < step_max ) then
        xf(:) = xsave(i, :)
    else
        xf(:) = xsave(step_max + 1, :)
    end if
    !
    xf_corrected = xf(:);
    !
    do j = 1, 6;
        if(j==2 .and. origin_switch==2)then  ! for unberthing condition on u_velo, lat lon input
            if(  xf( j ) >= Xfin( j ) ) xf_corrected( j ) = Xfin( j );
        elseif(j==2 .and. origin_switch==3)then  ! for unberthing condition on u_velo, X-Y coordinate input
            if(  xf( j ) >= Xfin( j ) ) xf_corrected( j ) = Xfin( j );    
        elseif(j==5)then
            if(abs(atan2(sin(xf( j ) - Xfin( j )), cos(xf( j ) - Xfin( j )))) <=xf_tol(j))then
                xf_corrected( j ) = Xfin( j );
            endif
        else
            if( abs( xf( j ) - Xfin( j ) ) <= abs( xf_tol( j ) )) xf_corrected( j ) = Xfin( j );
        endif 
        
    end do;
    !
    !   Calculation of objective function
    !   Basically this is minimum time problem
    Obj = 0.0d0  ! Objective function value
    Obj_waypoint = 0.0d0 ! Objective function waypoint portion
    !
    if( obj_switch == 1 )then;
        !   Objective function 1
        do j = 1, 6;
            if(j==1.or.j==3)then
                xf_weighted(j) = (xf_corrected(j) - Xfin(j))/wl;
            elseif(j==2.or.j==4)then
                xf_weighted(j) = (xf_corrected(j) - Xfin(j))/wU;
            elseif(j==5)then
                xf_weighted(j) =abs(atan2(sin(Xfin(j)-xf_corrected(j)), cos(Xfin(j) - xf_corrected(j)))) *wpsi
            elseif(j==6)then
                xf_weighted(j) = (xf_corrected(j) - Xfin(j))*wl/wU;
            endif
        end do;
        Obj_final_cond = dot_product(xf_weighted,xf_weighted) * TotalDeviation; 
        !
        Obj = Obj + w1 * Obj_final_cond;
        !   Add penalty 2 (For avoiding collision risk against berth)
        Obj = Obj + w2 * Totalcollision_value;
        
    else if( obj_switch == 2 )then;
        !   Objective function 2 (This idea was provided by Prof. Akimoto on 4/1/2020)
        do j = 1, 6;
            if(j==1.or.j==3)then
                xf_weighted(j) = (xf_corrected(j) - Xfin(j))/wl;
                xf_tol_weighted(j) = xf_tol(j)/wl;
            elseif(j==2.or.j==4)then
                xf_weighted(j) = (xf_corrected(j) - Xfin(j))/wU;
                xf_tol_weighted(j) = xf_tol(j)/wU;
            elseif(j==5)then
                xf_weighted(j) =abs(atan2(sin(Xfin(j)-xf_corrected(j)), cos(Xfin(j) - xf_corrected(j)))) *wpsi
                xf_tol_weighted(j) = xf_tol(j)*wpsi; 
            elseif(j==6)then
                xf_weighted(j) = (xf_corrected(j) - Xfin(j))*wl/wU;
                xf_tol_weighted(j) = xf_tol(j)*wl/wU;
            endif
        end do;
        Obj_final_cond = max( w1*dot_product(xf_weighted,xf_weighted), dot_product( xf_tol_weighted, xf_tol_weighted ) ) * TotalDeviation; 
        !
        Obj = Obj + Obj_final_cond;
        !   Add penalty 2 (For avoiding collision risk against berth)
        Obj = Obj + w2 * Totalcollision_value;
    else if( obj_switch == 3 )then;
        !   Objective function 3 (obj func which not use xdiviation during maneuver, only end stage)
        do j = 1, 6;
            if(j==1.or.j==3)then
                xf_weighted(j) = (xf_corrected(j) - Xfin(j))/wl;
                xf_tol_weighted(j) = xf_tol(j)/wl;
            elseif(j==2.or.j==4)then
                    xf_weighted(j) = (xf_corrected(j) - Xfin(j))/wU;
                    xf_tol_weighted(j) = xf_tol(j)/wU; 
            elseif(j==5)then
                xf_weighted(j) =abs(atan2(sin(Xfin(j)-xf_corrected(j)), cos(Xfin(j) - xf_corrected(j)))) *wpsi
                xf_tol_weighted(j) = xf_tol(j)*wpsi; 
            elseif(j==6)then
                xf_weighted(j) = (xf_corrected(j) - Xfin(j))*wl/wU;
                xf_tol_weighted(j) = xf_tol(j)*wl/wU;
            endif
        end do;
        
        Obj_final_cond = max( w1 * dot_product(xf_weighted,xf_weighted), dot_product( xf_tol_weighted, xf_tol_weighted ) ) * tf; 
        !
        Obj = Obj +  Obj_final_cond;
        !   Add penalty 2 (For avoiding collision risk against berth)
        Obj = Obj + w2 * Totalcollision_value;
        !   Add Waypoint portion of obj func
        if(switch_waypoint==1)then
            do k=1,num_waypoint
                do kk = 1,step_max+1
                    dist_waypointall(kk) = sqrt((xsave(kk,1)-x_waypoint(k))**2.0d0+(xsave(kk,3)-y_waypoint(k))**2.0d0)
                end do
                dist_waypoint(k) = minval(dist_waypointall(1:i))
                Obj_waypoint =  Obj_waypoint + (max(dist_waypoint(k), waypoint_tol)/wl)**2.0d0*tf
            end do
            
            Obj = Obj + Obj_waypoint    
        endif
    end if;
    if(Obj==0.0d0)then
        print *, 'TotalDeviation ', TotalDeviation
        print *, 'xf_corrected ', xf_corrected
        print *, 'xsave= ', xsave
        print *, 'xfin= ', xfin
        print *, 'dts= ', dts
        print *, 'dtf= ', dtf
        print *, 'tf= ', tf
        print *, 'nt= ', nt
        print *, 'xf_tol= ', xf_tol
        print *, 'Delta = ', delta_rudder
        print *, 'n_prop=', n_prop
        print *,  'n_bow=', n_bow
        print *,  'n_stern=', n_stern
        print *, 'XX= ', XX
        !   print *, 'Totalcollision_value ', Totalcollision_value
    end if
    
    !
    ! DEBUG CODE
    if(Idisp==1)then
        open(34,FILE='Trajecotry.csv'   ,STATUS='replace',action = 'write')
        time=0.0d0
        do i=1,step_max+1
            ni=int((i-2)/Ndiv)+1;
            if(i==1)write(34,'(F15.7,10(2X,F15.7))')&
            time(i),xsave(i,1),xsave(i,2),xsave(i,3),xsave(i,4),xsave(i,5),xsave(i,6),delta_rudder(ni), n_prop(ni),n_bow(ni),n_stern(ni);
            if(i>=2)write(34,'(F15.7,10(2X,F15.7))')&
            time(i),xsave(i,1),xsave(i,2),xsave(i,3),xsave(i,4),xsave(i,5),xsave(i,6),delta_rudder(ni), n_prop(ni),n_bow(ni),n_stern(ni);
        end do
        write(6,*)'hit any key';
        read (5,*)I;
        stop
    end if
    !
end subroutine BerthingSimulation